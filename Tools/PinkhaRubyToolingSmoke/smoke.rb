# frozen_string_literal: true

# Local compatibility checks for the locked Ruby tooling. No Fastlane lane runs.
ENV['FASTLANE_SKIP_UPDATE_CHECK'] = 'true'
ENV['FASTLANE_OPT_OUT_USAGE'] = 'true'
ENV['FASTLANE_HIDE_TIMESTAMP'] = 'true'

require 'bundler/setup'
require 'json'
require 'digest'
require 'tmpdir'
require 'fileutils'
require 'pathname'
require 'open3'

root = Pathname.new(ARGV.fetch(0, File.expand_path('../..', __dir__)))
checks = []
details = {}
check = lambda do |name, &body|
  body.call
  checks << { name: name, passed: true }
end
assert = lambda do |condition, message|
  raise message unless condition
end
lock_path = root.join('Gemfile.lock')
lock_before = Digest::SHA256.file(lock_path).hexdigest

begin
  specs = Bundler.load.specs.to_a
  versions = specs.to_h { |spec| [spec.name, spec.version.to_s] }
  details[:versions] = versions.sort.to_h
  details[:licenses] = specs.sort_by(&:name).to_h { |spec| [spec.name, spec.licenses] }
  check.call('shared Ruby selector and locked Bundler') do
    assert.call(RUBY_VERSION == root.join('.ruby-version').read.strip, 'Ruby selector mismatch')
    assert.call(Bundler::VERSION == Bundler.locked_gems.bundler_version.to_s, 'Bundler lock mismatch')
  end
  check.call('patched versions and original plugin pins') do
    {
      'fastlane' => '2.243.0', 'license_finder' => '7.2.3', 'rubyzip' => '3.7.1',
      'fastlane-plugin-badge' => '1.5.0', 'fastlane-plugin-sentry' => '1.15.0',
      'fastlane-plugin-versioning' => '0.6.0'
    }.each { |name, version| assert.call(versions.fetch(name) == version, "#{name} version mismatch") }
    assert.call(Gem::Requirement.new('>= 3.4.0', '< 4.0').satisfied_by?(Gem::Version.new(versions.fetch('rubyzip'))), 'rubyzip outside patched range')
  end
  check.call('every installed runtime requirement is satisfied') do
    by_name = specs.to_h { |spec| [spec.name, spec] }
    specs.each do |spec|
      assert.call(spec.required_ruby_version.satisfied_by?(Gem.ruby_version), "#{spec.name}: Ruby requirement")
      assert.call(spec.required_rubygems_version.satisfied_by?(Gem.rubygems_version), "#{spec.name}: RubyGems requirement")
      spec.runtime_dependencies.each do |dependency|
        actual = by_name[dependency.name] || Gem.loaded_specs[dependency.name]
        assert.call(actual && dependency.requirement.satisfied_by?(actual.version), "#{spec.name}: #{dependency.name} requirement")
      end
    end
  end
  check.call('original Xcodeproj Git revision is retained') do
    spec = Bundler.locked_gems.specs.find { |item| item.name == 'xcodeproj' }
    assert.call(spec.source.revision == '2b87c2caaf2e142818c0d5a780bb94e4b20962e6', 'Xcodeproj revision changed')
  end

  require 'zip'
  require 'fastlane'
  require 'fastlane/actions/get_info_plist_value'
  require 'xcodeproj'
  require 'license_finder'

  Dir.mktmpdir('pinkha-ruby-tooling-') do |temporary|
    temp = Pathname.new(temporary)
    check.call('rubyzip round-trips Hebrew text and binary members') do
      members = { 'notes/שלום.txt' => "שָׁלוֹם e\u0301 ≮\n".encode(Encoding::UTF_8).b,
                  'images/sample.bin' => [0, 1, 2, 127, 128, 254, 255].pack('C*') }
      archive = temp.join('document.zip')
      Zip::File.open(archive.to_s, create: true) do |zip|
        members.each { |name, bytes| zip.get_output_stream(name) { |stream| stream.write(bytes) } }
      end
      Zip::File.open(archive.to_s) do |zip|
        # Rubyzip returns raw (ASCII-8BIT) names by default. Compare exact bytes,
        # including Hebrew names, and use those same bytes for the original lookup.
        details[:zip_name_encodings] = zip.entries.map { |entry| entry.name.encoding.name }
        assert.call(zip.entries.map { |entry| entry.name.b }.sort == members.keys.map(&:b).sort, 'ZIP members changed')
        members.each { |name, bytes| assert.call(zip.read(name.b).b == bytes, "ZIP content changed: #{name}") }
      end
      details[:zip_members] = members.keys
    end
    check.call('Fastlane reads an Info.plist with the original action') do
      plist = temp.join('Info.plist')
      plist.write(<<~XML)
        <?xml version="1.0" encoding="UTF-8"?>
        <!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
        <plist version="1.0"><dict><key>CFBundleIdentifier</key><string>example.pinkha.compatibility</string></dict></plist>
      XML
      value = Fastlane::Actions::GetInfoPlistValueAction.run(path: plist.to_s, key: 'CFBundleIdentifier')
      assert.call(value == 'example.pinkha.compatibility', 'Info.plist value changed')
    end
    check.call('all original plugin actions register under Fastlane') do
      actions = {}
      %w[badge sentry versioning].each do |plugin|
        require "fastlane/plugin/#{plugin}"
        spec = specs.find { |item| item.name == "fastlane-plugin-#{plugin}" }
        files = Dir[File.join(spec.full_gem_path, 'lib/fastlane/plugin', plugin, 'actions/*.rb')]
        names = files.flat_map { |file| File.read(file).scan(/class\s+([A-Z]\w*)\s*<\s*Action/).flatten }
        assert.call(names.length == files.length && !names.empty?, "#{plugin} action enumeration mismatch")
        names.each do |name|
          assert.call(Fastlane::Actions.const_defined?(name, false), "#{plugin} missing #{name}")
          klass = Fastlane::Actions.const_get(name, false)
          assert.call(klass < Fastlane::Action && klass.respond_to?(:run), "#{plugin} invalid #{name}")
        end
        actions[plugin] = names.sort
      end
      details[:plugin_actions] = actions
    end
    check.call('original Fastlane source parses without executing lanes') do
      files = root.join('fastlane').children.select do |path|
        path.file? && !%w[.env Appfile Matchfile].include?(path.basename.to_s)
      end
      assert.call(files.any? { |path| path.basename.to_s == 'Fastfile' }, 'Fastfile missing')
      files.each { |path| RubyVM::InstructionSequence.compile_file(path.to_s) }
      details[:parsed_fastlane_files] = files.map { |path| path.basename.to_s }.sort
    end
    check.call('pinned Xcodeproj opens the original project without saving') do
      project = Xcodeproj::Project.open(root.join('Anytype.xcodeproj').to_s)
      names = project.targets.map(&:name)
      assert.call(names.include?('Anytype') && names.include?('AnytypeTests'), 'Original targets missing')
      details[:project_targets] = names.sort
    end

    prior_derived_data = ENV.delete('SPM_DERIVED_DATA')
    begin
      workspace = temp.join('spm')
      checkout = workspace.join('.build/checkouts/Witness')
      checkout.mkpath
      fastlane_spec = specs.find { |spec| spec.name == 'fastlane' }
      license_path = Dir[File.join(fastlane_spec.full_gem_path, 'LICENSE*')].find { |path| File.file?(path) }
      assert.call(license_path, 'Fastlane license file missing')
      FileUtils.cp(license_path, checkout.join('LICENSE'))
      state = { 'object' => { 'dependencies' => [
        { 'packageRef' => { 'name' => 'Witness', 'path' => 'https://example.invalid/witness.git' },
          'state' => { 'checkoutState' => { 'version' => '1.2.3', 'revision' => 'a' * 40 } },
          'subpath' => 'Witness' },
        { 'packageRef' => { 'name' => 'UnlicensedWitness', 'path' => 'https://example.invalid/unlicensed.git' },
          'state' => { 'checkoutState' => { 'version' => nil, 'revision' => 'b' * 40 } },
          'subpath' => 'UnlicensedWitness' }
      ] } }
      workspace.join('.build/workspace-state.json').write(JSON.generate(state))
      check.call('LicenseFinder reads local SPM versions and licenses without preparation') do
        manager = LicenseFinder::Spm.new(project_path: workspace)
        assert.call(manager.active?, 'Synthetic SPM workspace not detected')
        packages = manager.current_packages
        assert.call(packages.map(&:name) == %w[Witness UnlicensedWitness], 'SPM names changed')
        assert.call(packages.map(&:version) == ['1.2.3', 'b' * 40], 'SPM version/revision changed')
        assert.call(packages.first.licenses_from_spec.map(&:standard_id) == ['MIT'], 'MIT license not recognized')
        assert.call(packages.last.licenses_from_spec.empty?, 'Missing license was invented')
        assert.call(packages.none?(&:approved?), 'SPM packages were implicitly approved')
        details[:spm_packages] = packages.map { |package| { name: package.name, version: package.version, licenses: package.licenses_from_spec.map(&:standard_id), approved: package.approved? } }
      end
      check.call('LicenseFinder version command accepts the original lane CLI options') do
        decisions = temp.join('decisions.yml')
        stdout, stderr, status = Open3.capture3(
          Gem.ruby, Gem.bin_path('license_finder', 'license_finder'), 'version',
          '--enabled-package-managers', 'spm', '--decisions-file', decisions.to_s
        )
        details[:license_finder_cli_output] = { exit: status.exitstatus, stdout: stdout, stderr: stderr }
        assert.call(status.success? && stdout.strip == versions.fetch('license_finder') && stderr.empty?, "LicenseFinder CLI rejected version/options: #{stderr}")
        # Parse the lane's real arguments through the original Thor-backed CLI;
        # help text formatting is not the option contract.
        cli = LicenseFinder::CLI::Main.new([], ['--enabled-package-managers', 'spm', '--decisions-file', decisions.to_s])
        assert.call(cli.options['enabled_package_managers'] == ['spm'], 'SPM CLI option parsed incorrectly')
        assert.call(cli.options['decisions_file'] == decisions.to_s, 'Decisions CLI option parsed incorrectly')
        assert.call(!decisions.exist?, 'CLI version or parsing wrote license decisions')
        details[:license_finder_cli] = { exit: status.exitstatus, version_sha256: Digest::SHA256.hexdigest(stdout),
                                        enabled_package_managers: cli.options['enabled_package_managers'],
                                        decisions_file_parsed: true, version: stdout.strip }
      end
      check.call('LicenseFinder rejects a missing SPM workspace') do
        begin
          LicenseFinder::Spm.new(project_path: temp.join('missing')).current_packages
          raise 'Missing SPM workspace accepted'
        rescue LicenseFinder::Spm::SpmError
          # The original package manager owns this failure.
        end
      end
    ensure
      prior_derived_data ? ENV['SPM_DERIVED_DATA'] = prior_derived_data : ENV.delete('SPM_DERIVED_DATA')
    end
  end
  check.call('Gemfile.lock remains byte-identical') do
    assert.call(Digest::SHA256.file(lock_path).hexdigest == lock_before, 'Lock changed during compatibility checks')
  end
  details[:locked_platforms] = Bundler.locked_gems.platforms.map(&:to_s)
rescue StandardError, ScriptError => error
  details[:error] = { class: error.class.name, message: error.message, backtrace: error.backtrace&.first(12) }
ensure
  result = { passed: !details.key?(:error), checks: checks, details: details, lock_sha256: lock_before }
  puts JSON.pretty_generate(result)
  File.write(ENV['PINKHA_RUBY_SMOKE_RESULT'], JSON.pretty_generate(result) + "\n") if ENV['PINKHA_RUBY_SMOKE_RESULT']
end
exit(result[:passed] ? 0 : 1)
