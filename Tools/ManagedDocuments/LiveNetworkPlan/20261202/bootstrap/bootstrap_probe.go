// Source-only readiness helper. Build only after the owner reviews this exact
// source against the retained seven-module workspace. This is not an SDK,
// coordinator, membership authority, storage engine, or key generator.
package main

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/url"
	"os"
	"path/filepath"
	"reflect"
	"regexp"
	"strconv"
	"syscall"
	"time"

	consensusconfig "github.com/anyproto/any-sync-consensusnode/config"
	coordinatoraccount "github.com/anyproto/any-sync-coordinator/account"
	coordinatorconfig "github.com/anyproto/any-sync-coordinator/config"
	nodeconfig "github.com/anyproto/any-sync-node/config"
	"github.com/anyproto/any-sync/accountservice"
	"github.com/anyproto/any-sync/app"
	"github.com/anyproto/any-sync/app/logger"
	"github.com/anyproto/any-sync/commonspace/object/accountdata"
	"github.com/anyproto/any-sync/coordinator/coordinatorclient"
	"github.com/anyproto/any-sync/coordinator/nodeconfsource"
	"github.com/anyproto/any-sync/net/peerservice"
	"github.com/anyproto/any-sync/net/pool"
	"github.com/anyproto/any-sync/net/rpc/server"
	"github.com/anyproto/any-sync/net/secureservice"
	"github.com/anyproto/any-sync/net/transport/quic"
	"github.com/anyproto/any-sync/net/transport/yamux"
	"github.com/anyproto/any-sync/nodeconf"
	"github.com/anyproto/any-sync/nodeconf/nodeconfstore"
	"github.com/anyproto/any-sync/util/crypto"
	"go.mongodb.org/mongo-driver/bson"
	"go.mongodb.org/mongo-driver/mongo"
	"go.mongodb.org/mongo-driver/mongo/options"
	"go.mongodb.org/mongo-driver/mongo/readconcern"
	"go.mongodb.org/mongo-driver/mongo/readpref"
	"go.mongodb.org/mongo-driver/mongo/writeconcern"
	"gopkg.in/yaml.v3"
)

const runtimeRoot = "/mnt/development/projects/pro02-managed-network-live-runtime-20261202"
const replicaSet = "pro02_managed_rs"
const policy = "pinkha-managed-read-acl-v1"

type request struct {
	Action          string `json:"action"`
	ConfigurationID string `json:"configurationID,omitempty"`
	Epoch           uint64 `json:"epoch,omitempty"`
}

type databaseUser struct {
	Name     string `json:"name"`
	Database string `json:"database"`
	Password string `json:"password"`
}

type privateCredentials struct {
	Contract string         `json:"contract"`
	Users    []databaseUser `json:"users"`
}

type privateAccount struct {
	Account accountservice.Config `yaml:"account"`
}

type role struct {
	Name, Kind                 string
	TCP, QUIC, Control, Metric int
}

var roles = []role{
	{"tree-1", "tree", 4430, 5430, 18401, 19401},
	{"tree-2", "tree", 4431, 5431, 18402, 19402},
	{"tree-3", "tree", 4432, 5432, 18403, 19403},
	{"coordinator", "coordinator", 4830, 5830, 0, 19404},
	{"consensus", "consensus", 4530, 5530, 0, 19405},
}

// stageError contains only a constant operation name and numeric native error
// code. No Error() text, URI, input bytes, key, or server response is exported.
type stageError struct {
	Stage string
	Code  int32
}

func (e *stageError) Error() string { return e.Stage }
func fail(stage string, err error) error {
	code := int32(0)
	var command mongo.CommandError
	if errors.As(err, &command) {
		code = command.Code
	}
	return &stageError{Stage: stage, Code: code}
}

func path(parts ...string) string {
	return filepath.Join(append([]string{runtimeRoot}, parts...)...)
}

func privateRead(name string, max int64) ([]byte, error) {
	if filepath.Clean(name) != name || !filepath.IsAbs(name) {
		return nil, fail("private-path", nil)
	}
	rel, err := filepath.Rel(runtimeRoot, name)
	if err != nil || rel == "." || rel == ".." || len(rel) < 2 || rel[:2] == ".." {
		return nil, fail("private-path", nil)
	}
	for p := name; ; p = filepath.Dir(p) {
		st, err := os.Lstat(p)
		if err != nil || st.Mode()&os.ModeSymlink != 0 {
			return nil, fail("private-file-identity", nil)
		}
		sys, ok := st.Sys().(*syscall.Stat_t)
		if !ok || int(sys.Uid) != os.Getuid() || st.Mode().Perm()&0o077 != 0 {
			return nil, fail("private-file-owner", nil)
		}
		if p == runtimeRoot {
			break
		}
	}
	f, err := os.Open(name)
	if err != nil {
		return nil, fail("private-open", err)
	}
	defer f.Close()
	b, err := io.ReadAll(io.LimitReader(f, max+1))
	if err != nil || int64(len(b)) > max {
		return nil, fail("private-file-bound", nil)
	}
	return b, nil
}

func strictJSON(raw []byte, into any) error {
	d := json.NewDecoder(bytes.NewReader(raw))
	d.DisallowUnknownFields()
	if err := d.Decode(into); err != nil {
		return fail("json-shape", nil)
	}
	var more any
	if err := d.Decode(&more); err != io.EOF {
		return fail("json-trailing", nil)
	}
	return nil
}

func strictYAML(raw []byte, into any) error {
	d := yaml.NewDecoder(bytes.NewReader(raw))
	d.KnownFields(true)
	if err := d.Decode(into); err != nil {
		return fail("original-yaml-shape", nil)
	}
	var more any
	if err := d.Decode(&more); err != io.EOF {
		return fail("yaml-trailing", nil)
	}
	return nil
}

func writeNew(name string, body []byte) error {
	if filepath.Clean(name) != name || !filepath.IsAbs(name) {
		return fail("private-output-path", nil)
	}
	rel, err := filepath.Rel(runtimeRoot, name)
	if err != nil || rel == "." || rel == ".." || len(rel) < 2 || rel[:2] == ".." {
		return fail("private-output-root", nil)
	}
	for p := filepath.Dir(name); ; p = filepath.Dir(p) {
		st, e := os.Lstat(p)
		if e != nil || !st.IsDir() || st.Mode()&os.ModeSymlink != 0 {
			return fail("private-output-directory", nil)
		}
		sys, ok := st.Sys().(*syscall.Stat_t)
		if !ok || int(sys.Uid) != os.Getuid() || st.Mode().Perm()&0o077 != 0 {
			return fail("private-output-owner", nil)
		}
		if p == runtimeRoot {
			break
		}
	}
	f, err := os.OpenFile(name, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0o600)
	if err != nil {
		return fail("new-private-output", nil)
	}
	defer f.Close()
	if _, err := f.Write(body); err != nil {
		return fail("private-output-write", nil)
	}
	if err := f.Sync(); err != nil {
		return fail("private-output-sync", nil)
	}
	return nil
}

func digest(b []byte) string { h := sha256.Sum256(b); return hex.EncodeToString(h[:]) }

func credentials() (privateCredentials, error) {
	var c privateCredentials
	b, err := privateRead(path("private", "mongo", "credentials.json"), 16384)
	if err != nil {
		return c, err
	}
	if err = strictJSON(b, &c); err != nil {
		return c, err
	}
	expected := [][2]string{
		{"pro02_bootstrap", "admin"},
		{"pro02_coordinator", "pro02_managed_coordinator"},
		{"pro02_consensus", "pro02_managed_consensus"},
		{"pro02_probe", "pro02_managed_bootstrap_probe"},
	}
	if c.Contract != "pinkha-private-mongo-bootstrap-v1" || len(c.Users) != len(expected) {
		return c, fail("credential-scope", nil)
	}
	seen := map[string]bool{}
	for i, u := range c.Users {
		if u.Name != expected[i][0] || u.Database != expected[i][1] ||
			!regexp.MustCompile("^[A-Za-z0-9_-]{64}$").MatchString(u.Password) || seen[u.Password] {
			return c, fail("credential-scope", nil)
		}
		seen[u.Password] = true
	}
	return c, nil
}

func privateURI(u databaseUser) string {
	return "mongodb://" + url.UserPassword(u.Name, u.Password).String() +
		"@localhost:27017/" + u.Database + "?replicaSet=" + replicaSet +
		"&authSource=" + u.Database + "&authMechanism=SCRAM-SHA-256&w=majority"
}

func validateAccount(c accountservice.Config) (*accountdata.AccountKeys, error) {
	signing, err := crypto.DecodeKeyFromString(c.SigningKey, crypto.UnmarshalEd25519PrivateKey, nil)
	if err != nil {
		return nil, fail("original-signing-key-decode", nil)
	}
	peer, err := crypto.DecodeKeyFromString(c.PeerKey, crypto.UnmarshalEd25519PrivateKey, nil)
	if err != nil {
		return nil, fail("original-peer-key-decode", nil)
	}
	keys := accountdata.New(peer, signing)
	if keys.PeerId != c.PeerId {
		return nil, fail("original-peer-identity-mismatch", nil)
	}
	return keys, nil
}

func loopback(port int) string { return "127.0.0.1:" + strconv.Itoa(port) }

func loadNetwork() (nodeconf.Configuration, error) {
	var n nodeconf.Configuration
	b, err := privateRead(path("private", "config", "network.yml"), 65536)
	if err != nil {
		return n, err
	}
	if err = strictYAML(b, &n); err != nil {
		return n, err
	}
	if err = checkRing(n, nil); err != nil {
		return n, err
	}
	return n, nil
}

func checkRing(n nodeconf.Configuration, expected *nodeconf.Configuration) error {
	if len(n.Nodes) != 5 || n.NetworkId == "" || n.FileNetworkId != "" || n.Id == "" {
		return fail("original-ring-shape", nil)
	}
	if _, err := crypto.DecodeNetworkId(n.NetworkId); err != nil {
		return fail("original-network-identity", nil)
	}
	seen := map[string]bool{}
	for i, r := range roles {
		x := n.Nodes[i]
		if x.PeerId == "" || seen[x.PeerId] || len(x.Types) != 1 ||
			string(x.Types[0]) != r.Kind ||
			!reflect.DeepEqual(x.Addresses, []string{loopback(r.TCP), "quic://" + loopback(r.QUIC)}) {
			return fail("original-loopback-ring", nil)
		}
		seen[x.PeerId] = true
	}
	if expected != nil && (n.NetworkId != expected.NetworkId ||
		!reflect.DeepEqual(n.Nodes, expected.Nodes) || n.FileNetworkId != expected.FileNetworkId) {
		return fail("served-ring-mismatch", nil)
	}
	return nil
}

func prepareConfigurations() (map[string]any, error) {
	c, err := credentials()
	if err != nil {
		return nil, err
	}
	var origin, generated nodeconf.Configuration
	var authority privateAccount
	for name, target := range map[string]any{
		"network-origin.yml": &origin, "nodes.yml": &generated, "network-authority.yml": &authority,
	} {
		b, err := privateRead(path("private", "generated", name), 65536)
		if err != nil {
			return nil, err
		}
		if err = strictYAML(b, target); err != nil {
			return nil, err
		}
	}
	authorityKeys, err := validateAccount(authority.Account)
	if err != nil {
		return nil, err
	}
	if authorityKeys.SignKey.GetPublic().Network() != origin.NetworkId ||
		len(origin.Nodes) != 1 || origin.Nodes[0].PeerId != authority.Account.PeerId ||
		!reflect.DeepEqual(origin.Nodes[0].Types, []nodeconf.NodeType{nodeconf.NodeTypeCoordinator}) ||
		!reflect.DeepEqual(origin.Nodes[0].Addresses, []string{loopback(4830)}) ||
		generated.NetworkId != "" || len(generated.Nodes) != 5 || generated.Epoch != 0 ||
		generated.FileNetworkId != "" || !generated.CreationTime.IsZero() {
		return nil, fail("original-generator-contract", nil)
	}
	generated.NetworkId = origin.NetworkId
	accounts := make([]accountservice.Config, 5)
	for i, r := range roles {
		var a privateAccount
		b, err := privateRead(path("private", "generated", fmt.Sprintf("account%d.yml", i)), 16384)
		if err != nil {
			return nil, err
		}
		if err = strictYAML(b, &a); err != nil {
			return nil, err
		}
		n := &generated.Nodes[i]
		if n.PeerId != a.Account.PeerId || n.PeerId == authority.Account.PeerId ||
			!reflect.DeepEqual(n.Types, []nodeconf.NodeType{nodeconf.NodeType(r.Kind)}) ||
			!reflect.DeepEqual(n.Addresses, []string{loopback(r.TCP)}) {
			return nil, fail("original-generated-role", nil)
		}
		// Exact original compose wiring: retain each independently generated
		// peer key, copy only the original network signing key to these roles.
		if r.Kind == "coordinator" || r.Kind == "consensus" {
			a.Account.SigningKey = authority.Account.SigningKey
		}
		if _, err = validateAccount(a.Account); err != nil {
			return nil, err
		}
		accounts[i] = a.Account
		n.Addresses = append(n.Addresses, "quic://"+loopback(r.QUIC))
	}
	if err = checkRing(generated, nil); err != nil {
		return nil, err
	}
	networkBytes, err := yaml.Marshal(generated)
	if err != nil {
		return nil, fail("network-serialize", nil)
	}
	if err = writeNew(path("private", "config", "network.yml"), networkBytes); err != nil {
		return nil, err
	}
	digests := map[string]string{"network.yml": digest(networkBytes)}
	for i, r := range roles {
		common := map[string]any{
			"account": accounts[i], "network": generated,
			"networkStorePath": path("data", r.Name, "network"), "networkUpdateIntervalSec": 2,
			"drpc":   map[string]any{"stream": map[string]any{"timeoutMilliseconds": 10000, "maxMsgSizeMb": 256}, "snappy": true},
			"yamux":  map[string]any{"listenAddrs": []string{loopback(r.TCP)}, "writeTimeoutSec": 10, "dialTimeoutSec": 10},
			"quic":   map[string]any{"listenAddrs": []string{loopback(r.QUIC)}, "writeTimeoutSec": 10, "dialTimeoutSec": 10},
			"metric": map[string]any{"addr": loopback(r.Metric)},
			"secure": map[string]any{"advertiseManagedReadPolicy": r.Kind == "tree", "requireClientAuth": false},
		}
		var typed any
		switch r.Kind {
		case "tree":
			common["apiServer"] = map[string]any{"listenAddr": loopback(r.Control)}
			common["space"] = map[string]any{"gcTTL": 60, "syncPeriod": 5}
			common["storage"] = map[string]any{"path": path("data", r.Name, "legacy"), "anyStorePath": path("data", r.Name, "any-store"), "anyStoreSynchronous": "full"}
			common["nodeSync"] = map[string]any{"hotSync": map[string]any{"simultaneousRequests": 32}, "syncOnStart": true, "periodicSyncHours": 2}
			common["limiter"] = map[string]any{"default": map[string]any{"rps": 10, "burst": 20}}
			common["s3Store"] = map[string]any{"enabled": false}
			common["archive"] = map[string]any{"enabled": false}
			common["log"] = map[string]any{"production": true, "defaultLevel": "info", "levels": []any{}, "format": 2}
			typed = &nodeconfig.Config{}
		case "coordinator":
			common["mongo"] = map[string]any{"connect": privateURI(c.Users[1]), "database": c.Users[1].Database}
			common["inbox"] = map[string]any{"collName": "inboxMessages", "fetchLimit": 1000}
			common["spaceStatus"] = map[string]any{"runSeconds": 20, "deletionPeriodDays": 1}
			common["defaultLimits"] = map[string]any{"spaceMembersRead": 1000, "spaceMembersWrite": 100, "sharedSpacesLimit": 10, "fileStorageLimitBytes": 0}
			typed = &coordinatorconfig.Config{}
		case "consensus":
			common["mongo"] = map[string]any{"connect": privateURI(c.Users[2]), "database": c.Users[2].Database, "logCollection": "log"}
			common["deletion"] = map[string]any{"enable": true}
			common["log"] = map[string]any{"production": true, "defaultLevel": "info", "levels": []any{}, "format": 2}
			typed = &consensusconfig.Config{}
		}
		b, err := yaml.Marshal(common)
		if err != nil || strictYAML(b, typed) != nil {
			return nil, fail("original-service-config-contract", nil)
		}
		if err = writeNew(path("private", "config", r.Name+".yml"), b); err != nil {
			return nil, err
		}
		digests[r.Name+".yml"] = digest(b)
	}
	return map[string]any{"state": "private_original_configs_created", "networkID": generated.NetworkId,
		"nodes": publicNodes(generated), "configDigests": digests, "treePolicy": policy,
		"coordinatorConsensusPolicy": "", "keyGenerator": "original-anyconf-v0.6.1"}, nil
}

func publicNodes(n nodeconf.Configuration) []map[string]any {
	out := make([]map[string]any, len(n.Nodes))
	for i, x := range n.Nodes {
		out[i] = map[string]any{"peerID": x.PeerId, "role": string(x.Types[0]), "addresses": x.Addresses}
	}
	return out
}

func mongoConnect(ctx context.Context, user *databaseUser, direct bool) (*mongo.Client, error) {
	o := options.Client().SetHosts([]string{"127.0.0.1:27017"}).
		SetServerSelectionTimeout(5 * time.Second).SetConnectTimeout(5 * time.Second).
		SetSocketTimeout(10 * time.Second).SetMaxPoolSize(4).
		SetWriteConcern(writeconcern.Majority())
	if direct {
		o.SetDirect(true)
	} else {
		o.SetReplicaSet(replicaSet)
	}
	if user != nil {
		o.SetAuth(options.Credential{AuthMechanism: "SCRAM-SHA-256", AuthSource: user.Database, Username: user.Name, Password: user.Password})
	}
	return mongo.Connect(ctx, o)
}

func closeMongo(c *mongo.Client) {
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	_ = c.Disconnect(ctx)
}

func mongoBootstrap(ctx context.Context) (map[string]any, error) {
	c, err := credentials()
	if err != nil {
		return nil, err
	}
	unauth, err := mongoConnect(ctx, nil, true)
	if err != nil {
		return nil, fail("mongo-fresh-connect", err)
	}
	defer closeMongo(unauth)
	// Only this new owned empty database is eligible for the documented
	// localhost exception. AlreadyInitialized is a failure, never a retry.
	rs := bson.D{{"_id", replicaSet}, {"members", bson.A{bson.D{{"_id", 0}, {"host", "localhost:27017"}}}}}
	if err = unauth.Database("admin").RunCommand(ctx, bson.D{{"replSetInitiate", rs}}).Err(); err != nil {
		return nil, fail("mongo-fresh-replica-init", err)
	}
	deadline := time.Now().Add(45 * time.Second)
	for {
		var hello struct {
			Writable bool   `bson:"isWritablePrimary"`
			SetName  string `bson:"setName"`
		}
		err = unauth.Database("admin").RunCommand(ctx, bson.D{{"hello", 1}}).Decode(&hello)
		if err == nil && hello.Writable && hello.SetName == replicaSet {
			break
		}
		if time.Now().After(deadline) || ctx.Err() != nil {
			return nil, fail("mongo-primary-timeout", err)
		}
		select {
		case <-ctx.Done():
			return nil, fail("mongo-cancelled", nil)
		case <-time.After(200 * time.Millisecond):
		}
	}
	adminRoles := bson.A{
		bson.D{{"role", "userAdminAnyDatabase"}, {"db", "admin"}},
		bson.D{{"role", "clusterAdmin"}, {"db", "admin"}},
	}
	if err = unauth.Database("admin").RunCommand(ctx, bson.D{{"createUser", c.Users[0].Name},
		{"pwd", c.Users[0].Password}, {"roles", adminRoles}, {"mechanisms", bson.A{"SCRAM-SHA-256"}}}).Err(); err != nil {
		return nil, fail("mongo-first-admin", err)
	}
	admin, err := mongoConnect(ctx, &c.Users[0], false)
	if err != nil {
		return nil, fail("mongo-admin-connect", err)
	}
	defer closeMongo(admin)
	for _, u := range c.Users[1:] {
		if err = admin.Database(u.Database).RunCommand(ctx, bson.D{{"createUser", u.Name}, {"pwd", u.Password},
			{"roles", bson.A{bson.D{{"role", "readWrite"}, {"db", u.Database}}}},
			{"mechanisms", bson.A{"SCRAM-SHA-256"}}}).Err(); err != nil {
			return nil, fail("mongo-scoped-user", err)
		}
	}
	return mongoReadiness(ctx, true)
}

func unauthorized(err error) bool {
	var command mongo.CommandError
	if errors.As(err, &command) && command.Code == 13 {
		return true
	}
	var write mongo.WriteException
	if errors.As(err, &write) && len(write.WriteErrors) > 0 {
		for _, x := range write.WriteErrors {
			if x.Code != 13 {
				return false
			}
		}
		return true
	}
	return false
}

func mongoReadiness(ctx context.Context, transact bool) (map[string]any, error) {
	c, err := credentials()
	if err != nil {
		return nil, err
	}
	admin, err := mongoConnect(ctx, &c.Users[0], false)
	if err != nil {
		return nil, fail("mongo-admin-auth", err)
	}
	defer closeMongo(admin)
	if err = admin.Ping(ctx, readpref.Primary()); err != nil {
		return nil, fail("mongo-admin-primary", err)
	}
	var rs struct {
		Set     string `bson:"set"`
		State   int32  `bson:"myState"`
		Members []struct {
			Name   string `bson:"name"`
			Health int32  `bson:"health"`
		} `bson:"members"`
	}
	if err = admin.Database("admin").RunCommand(ctx, bson.D{{"replSetGetStatus", 1}}).Decode(&rs); err != nil {
		return nil, fail("mongo-rs-status", err)
	}
	if rs.Set != replicaSet || rs.State != 1 || len(rs.Members) != 1 || rs.Members[0].Name != "localhost:27017" || rs.Members[0].Health != 1 {
		return nil, fail("mongo-rs-scope", nil)
	}
	for i, u := range c.Users {
		var info struct {
			Users []struct {
				User  string `bson:"user"`
				DB    string `bson:"db"`
				Roles []struct {
					Role string `bson:"role"`
					DB   string `bson:"db"`
				} `bson:"roles"`
			} `bson:"users"`
		}
		if err = admin.Database(u.Database).RunCommand(ctx, bson.D{{"usersInfo", u.Name}, {"showCredentials", false}}).Decode(&info); err != nil {
			return nil, fail("mongo-user-scope-read", err)
		}
		expected := map[string]string{"readWrite": u.Database}
		if i == 0 {
			expected = map[string]string{"userAdminAnyDatabase": "admin", "clusterAdmin": "admin"}
		}
		if len(info.Users) != 1 || info.Users[0].User != u.Name || info.Users[0].DB != u.Database || len(info.Users[0].Roles) != len(expected) {
			return nil, fail("mongo-user-scope", nil)
		}
		for _, r := range info.Users[0].Roles {
			if expected[r.Role] != r.DB {
				return nil, fail("mongo-user-roles", nil)
			}
			delete(expected, r.Role)
		}
		if len(expected) != 0 {
			return nil, fail("mongo-user-roles", nil)
		}
	}
	probe, err := mongoConnect(ctx, &c.Users[3], false)
	if err != nil {
		return nil, fail("mongo-probe-auth", err)
	}
	defer closeMongo(probe)
	db := probe.Database(c.Users[3].Database)
	coll := db.Collection("readiness")
	if transact {
		if err = db.CreateCollection(ctx, "readiness"); err != nil {
			return nil, fail("mongo-probe-collection", err)
		}
		session, err := probe.StartSession()
		if err != nil {
			return nil, fail("mongo-probe-session", err)
		}
		defer session.EndSession(context.Background())
		err = mongo.WithSession(ctx, session, func(sc mongo.SessionContext) error {
			if e := session.StartTransaction(options.Transaction().SetReadConcern(readconcern.Snapshot()).SetWriteConcern(writeconcern.Majority())); e != nil {
				return e
			}
			if _, e := coll.InsertMany(sc, []any{bson.D{{"_id", "committed-a"}, {"value", "exact-public-probe-a"}}, bson.D{{"_id", "committed-b"}, {"value", "exact-public-probe-b"}}}); e != nil {
				return e
			}
			return session.CommitTransaction(sc)
		})
		if err != nil {
			return nil, fail("mongo-majority-commit", err)
		}
		err = mongo.WithSession(ctx, session, func(sc mongo.SessionContext) error {
			if e := session.StartTransaction(); e != nil {
				return e
			}
			if _, e := coll.InsertOne(sc, bson.D{{"_id", "aborted"}, {"value", "must-not-exist"}}); e != nil {
				return e
			}
			return session.AbortTransaction(sc)
		})
		if err != nil {
			return nil, fail("mongo-abort", err)
		}
		stream, err := coll.Watch(ctx, mongo.Pipeline{}, options.ChangeStream().SetMaxAwaitTime(500*time.Millisecond))
		if err != nil {
			return nil, fail("mongo-change-stream-open", err)
		}
		defer stream.Close(context.Background())
		if _, err = coll.InsertOne(ctx, bson.D{{"_id", "stream-event"}, {"value", "exact-public-stream"}}); err != nil {
			return nil, fail("mongo-change-stream-write", err)
		}
		found := false
		until := time.Now().Add(10 * time.Second)
		for !found && time.Now().Before(until) && ctx.Err() == nil {
			if stream.TryNext(ctx) {
				var event struct {
					Operation string `bson:"operationType"`
					Document  struct {
						ID    string `bson:"_id"`
						Value string `bson:"value"`
					} `bson:"fullDocument"`
				}
				if err = stream.Decode(&event); err != nil {
					return nil, fail("mongo-change-stream-decode", err)
				}
				found = event.Operation == "insert" && event.Document.ID == "stream-event" && event.Document.Value == "exact-public-stream"
			} else if stream.Err() != nil {
				return nil, fail("mongo-change-stream-next", stream.Err())
			}
		}
		if !found {
			return nil, fail("mongo-change-stream-timeout", nil)
		}
	}
	for id, expected := range map[string]string{"committed-a": "exact-public-probe-a", "committed-b": "exact-public-probe-b", "stream-event": "exact-public-stream"} {
		var row struct {
			ID    string `bson:"_id"`
			Value string `bson:"value"`
		}
		if err = coll.FindOne(ctx, bson.D{{"_id", id}}).Decode(&row); err != nil || row.ID != id || row.Value != expected {
			return nil, fail("mongo-exact-committed-readback", err)
		}
	}
	if err = coll.FindOne(ctx, bson.D{{"_id", "aborted"}}).Err(); !errors.Is(err, mongo.ErrNoDocuments) {
		return nil, fail("mongo-abort-readback", err)
	}
	for i, u := range c.Users[1:3] {
		client, e := mongoConnect(ctx, &u, false)
		if e != nil {
			return nil, fail("mongo-service-auth", e)
		}
		other := c.Users[2-i].Database
		e = client.Database(other).Collection("scope_denial").FindOne(ctx, bson.D{}).Err()
		if !unauthorized(e) {
			closeMongo(client)
			return nil, fail("mongo-cross-db-read-not-denied", e)
		}
		_, e = client.Database(other).Collection("scope_denial").InsertOne(ctx, bson.D{{"_id", "must-not-write"}})
		closeMongo(client)
		if !unauthorized(e) {
			return nil, fail("mongo-cross-db-write-not-denied", e)
		}
	}
	noauth, err := mongoConnect(ctx, nil, false)
	if err != nil {
		return nil, fail("mongo-negative-connect", err)
	}
	defer closeMongo(noauth)
	err = noauth.Database(c.Users[3].Database).Collection("readiness").FindOne(ctx, bson.D{}).Err()
	if !unauthorized(err) {
		return nil, fail("mongo-unauth-read-not-denied", err)
	}
	_, err = noauth.Database(c.Users[3].Database).Collection("readiness").InsertOne(ctx, bson.D{{"_id", "unauth-must-not-write"}})
	if !unauthorized(err) {
		return nil, fail("mongo-unauth-write-not-denied", err)
	}
	return map[string]any{"state": "authenticated_mongo_ready", "replicaSet": replicaSet, "primary": "localhost:27017",
		"exactScopedRoles": true, "majorityCommitExactReadback": true, "abortAbsent": true, "changeStreamEventRetained": true,
		"newTransactionAndChangeStreamExecuted": transact, "unauthenticatedReadWriteDenied": true, "crossServiceDatabaseReadWriteDenied": true}, nil
}

func servedNetwork(ctx context.Context, req request) (result map[string]any, retErr error) {
	expected, err := loadNetwork()
	if err != nil {
		return nil, err
	}
	if !regexp.MustCompile("^[a-f0-9]{24}$").MatchString(req.ConfigurationID) || req.Epoch != 1 {
		return nil, fail("fresh-confapply-receipt", nil)
	}
	var authority privateAccount
	b, err := privateRead(path("private", "generated", "network-authority.yml"), 16384)
	if err != nil {
		return nil, err
	}
	if err = strictYAML(b, &authority); err != nil {
		return nil, err
	}
	keys, err := validateAccount(authority.Account)
	if err != nil || keys.SignKey.GetPublic().Network() != expected.NetworkId {
		return nil, fail("probe-original-authority", nil)
	}
	for _, n := range expected.Nodes {
		if n.PeerId == authority.Account.PeerId {
			return nil, fail("probe-duplicates-service", nil)
		}
	}
	cfg := &coordinatorconfig.Config{Account: authority.Account, Network: expected,
		NetworkStorePath: path("data", "readiness", "network"), NetworkUpdateIntervalSec: 600}
	cfg.Drpc.Stream.MaxMsgSizeMb = 4
	cfg.Drpc.Stream.TimeoutMilliseconds = 10000
	cfg.Yamux = yamux.Config{DialTimeoutSec: 5, WriteTimeoutSec: 5}
	cfg.Quic = quic.Config{DialTimeoutSec: 5, WriteTimeoutSec: 5}
	// All real original components. No test account, mock NodeConf, custom
	// transport, listener, document SDK owner or membership database.
	source := nodeconfsource.New()
	a := new(app.App)
	a.Register(cfg).Register(coordinatoraccount.New()).Register(nodeconfstore.New()).
		Register(nodeconf.New()).Register(source).Register(coordinatorclient.New()).
		Register(peerservice.New()).Register(pool.New()).Register(secureservice.New()).
		Register(server.New()).Register(yamux.New()).Register(quic.New())
	if err = a.Start(ctx); err != nil {
		return nil, fail("original-read-client-start", err)
	}
	defer func() {
		closeCtx, cancel := context.WithTimeout(context.Background(), 20*time.Second)
		defer cancel()
		if err := a.Close(closeCtx); err != nil {
			result = nil
			retErr = fail("original-read-client-close", err)
		}
	}()
	served, err := source.GetLast(ctx, "")
	if err != nil {
		return nil, fail("original-coordinator-served-rpc", err)
	}
	if err = checkRing(served, &expected); err != nil {
		return nil, err
	}
	if served.Id != req.ConfigurationID || served.Epoch != req.Epoch || served.CreationTime.IsZero() {
		return nil, fail("served-confapply-assignment-mismatch", nil)
	}
	clientYAML, err := yaml.Marshal(served)
	if err != nil {
		return nil, fail("served-original-yaml", nil)
	}
	if err = writeNew(path("evidence", "client.yml"), clientYAML); err != nil {
		return nil, err
	}
	return map[string]any{"state": "actual_coordinator_configuration_read", "configurationID": served.Id,
		"networkID": served.NetworkId, "epoch": served.Epoch, "nodes": publicNodes(served),
		"clientConfigSHA256": digest(clientYAML), "clientConfigBytes": len(clientYAML),
		"method":         "original-coordinatorclient/network-signature-check+nodeconfsource.GetLast",
		"extraSDKOwners": 0, "configuredListenerAddresses": 0}, nil
}

func run() (map[string]any, error) {
	if os.Geteuid() == 0 || len(os.Args) != 1 {
		return nil, fail("helper-invocation", nil)
	}
	syscall.Umask(0o077)
	raw, err := io.ReadAll(io.LimitReader(os.Stdin, 4097))
	if err != nil || len(raw) > 4096 {
		return nil, fail("stdin-bound", nil)
	}
	var req request
	if err = strictJSON(raw, &req); err != nil {
		return nil, err
	}
	ctx, cancel := context.WithTimeout(context.Background(), 120*time.Second)
	defer cancel()
	switch req.Action {
	case "prepare-configs":
		return prepareConfigurations()
	case "mongo-bootstrap":
		return mongoBootstrap(ctx)
	case "mongo-readiness":
		return mongoReadiness(ctx, false)
	case "read-served-network":
		return servedNetwork(ctx, req)
	default:
		return nil, fail("unknown-action", nil)
	}
}

func main() {
	defer func() {
		if recover() != nil {
			_ = json.NewEncoder(os.Stdout).Encode(map[string]any{"contract": "pinkha-bootstrap-probe-result-v1", "state": "failed", "stage": "original-component-panic"})
			os.Exit(1)
		}
	}()
	// The controller captures and sanitizes stderr too. Suppress original
	// component diagnostics here; only allowlisted structured output survives.
	logger.SetNamedLevels(logger.LevelsFromStr("*=FATAL"))
	result, err := run()
	if err != nil {
		stage := "unclassified"
		code := int32(0)
		var s *stageError
		if errors.As(err, &s) {
			stage = s.Stage
			code = s.Code
		}
		_ = json.NewEncoder(os.Stdout).Encode(map[string]any{"contract": "pinkha-bootstrap-probe-result-v1", "state": "failed", "stage": stage, "nativeCode": code})
		os.Exit(1)
	}
	result["contract"] = "pinkha-bootstrap-probe-result-v1"
	_ = json.NewEncoder(os.Stdout).Encode(result)
}
