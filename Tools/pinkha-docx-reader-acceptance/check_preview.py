#!/usr/bin/env python3
"""Read-only, bounded witness check for one genuine installed QuickLook DOCX preview.

This does not render, modify, import or reconstruct a document. Raw native HTML and
attachments are retained. A changed image representation requires a separately
qualified original ImageIO pixel comparison; a hash difference is not image loss.
"""
import hashlib
import json
import pathlib
import urllib.parse
from html.parser import HTMLParser

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input",
        "link", "meta", "param", "source", "track", "wbr"}
BLOCK = {"p", "h1", "h2", "h3", "h4", "h5", "h6", "li", "td", "th", "div"}

def sha(data):
    return hashlib.sha256(data).hexdigest()

class Tree(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.nodes = [{"id": 0, "tag": "#document", "attributes": [], "children": []}]
        self.stack = [0]
        self.errors = []

    def handle_starttag(self, tag, attrs):
        identifier = len(self.nodes)
        if len({key for key, _ in attrs}) != len(attrs):
            self.errors.append("Duplicate attributes on node " + str(identifier))
        self.nodes.append({"id": identifier, "tag": tag, "attributes": attrs,
                           "parent": self.stack[-1], "children": []})
        self.nodes[self.stack[-1]]["children"].append({"node": identifier})
        if tag not in VOID:
            self.stack.append(identifier)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.stack.pop()

    def handle_endtag(self, tag):
        indices = [i for i, node in enumerate(self.stack) if self.nodes[node]["tag"] == tag]
        if not indices:
            self.errors.append("Unmatched end tag " + tag)
            return
        index = indices[-1]
        if index != len(self.stack) - 1:
            self.errors.append("Implicit closure before end tag " + tag)
        del self.stack[index:]

    def handle_data(self, data):
        self.nodes[self.stack[-1]]["children"].append({"text": data})

    def attr(self, identifier):
        return dict(self.nodes[identifier]["attributes"])

    def descendants(self, identifier):
        result = [identifier]
        for child in self.nodes[identifier]["children"]:
            if "node" in child:
                result.extend(self.descendants(child["node"]))
        return result

    def hidden(self, identifier):
        while identifier:
            node = self.nodes[identifier]
            attributes = self.attr(identifier)
            style = attributes.get("style", "").replace(" ", "").lower()
            if node["tag"] in {"head", "style", "script", "template"} or \
                    "hidden" in attributes or attributes.get("aria-hidden") == "true" or \
                    "display:none" in style or "visibility:hidden" in style:
                return True
            identifier = node.get("parent", 0)
        return False

    def text(self, identifier, omit=()):
        if identifier in omit or self.hidden(identifier):
            return ""
        if self.nodes[identifier]["tag"] == "br":
            return "\n"
        return "".join(child["text"] if "text" in child else self.text(child["node"], omit)
                       for child in self.nodes[identifier]["children"])

def verify(preview_root, witness):
    preview_root = pathlib.Path(preview_root)
    files = sorted(p for p in preview_root.rglob("*") if p.is_file())
    if any(p.is_symlink() for p in preview_root.rglob("*")):
        raise ValueError("Native preview has a symlink; resource binding is unqualified")
    html = [p for p in files if p.name == "Preview.html"]
    if len(html) != 1:
        raise ValueError("Expected exactly one genuine Preview.html, found " + str(len(html)))
    raw = html[0].read_bytes()
    if len(raw) > 2 * 1024 * 1024:
        raise ValueError("Native HTML exceeds this frozen small-document bound")
    tree = Tree()
    tree.feed(raw.decode("utf-8"))
    tree.close()
    body_nodes = [n["id"] for n in tree.nodes if n["tag"] == "body"]
    if len(body_nodes) != 1:
        raise ValueError("Native preview has an ambiguous body")
    body = body_nodes[0]
    visible = [i for i in tree.descendants(body) if not tree.hidden(i)]
    source = witness["originalSource"]
    checks = []
    def check(name, passed, observation):
        checks.append({"name": name, "passed": passed, "observation": observation})

    check("native_html_parse", not tree.errors, tree.errors)
    # A stylesheet can hide content without a local inline property. Never count
    # such a document as visibly preserved without a real stylesheet/render check.
    raw_css = raw.decode("utf-8").replace(" ", "").lower()
    hidden_css = any(token in raw_css for token in ("display:none", "visibility:hidden", "font-size:0;"))
    check("no_unresolved_hidden_content", not hidden_css,
          "Hidden CSS requires an independently qualified rendered check" if hidden_css else "No hidden-content CSS found")

    links = [i for i in visible if tree.nodes[i]["tag"] == "a"]
    expected_link = [i for i in links
                     if tree.attr(i).get("href") == source["linkTarget"] and
                     tree.text(i) == source["linkText"]]
    external_links = [i for i in links if tree.attr(i).get("href") and
                      not tree.attr(i)["href"].startswith("#")]
    check("external_source_link", len(expected_link) == 1 and external_links == expected_link,
          [{"node": i, "href": tree.attr(i).get("href"), "text": tree.text(i)} for i in links
           if tree.attr(i).get("href", "").startswith(("https:", "http:"))])

    targets = {}
    for i in visible:
        for key in ("id", "name"):
            value = tree.attr(i).get(key)
            if value is not None:
                targets.setdefault(value, set()).add(i)
    callouts = []
    for i in links:
        href = tree.attr(i).get("href", "")
        if href.startswith("#") and tree.text(i) == source["note"]["id"]:
            target = urllib.parse.unquote(href[1:])
            callouts.append({"node": i, "fragment": target,
                             "targets": sorted(targets.get(target, set()))})
    valid_callouts = [c for c in callouts if len(c["targets"]) == 1]
    check("unique_reachable_footnote_reference", len(callouts) == len(valid_callouts) == 1, callouts)
    omit = {c["node"] for c in valid_callouts}
    paragraphs = [i for i in visible if tree.nodes[i]["tag"] in
                  {"p", "h1", "h2", "h3", "h4", "h5", "h6"}]
    paragraph_text = [{"node": i, "text": tree.text(i), "withoutProvenNoteCallout": tree.text(i, omit)}
                      for i in paragraphs]
    ordered = [source["title"], source["body"], source["table"]["rows"][0][0]]
    found = [[p["node"] for p in paragraph_text if p["withoutProvenNoteCallout"] == value]
             for value in ordered]
    check("complete_source_text_in_original_order",
          all(len(x) == 1 for x in found) and [x[0] for x in found] == sorted(x[0] for x in found),
          {"source": ordered, "matches": found, "paragraphs": paragraph_text,
           "unicodeNormalization": False})

    tables = [i for i in visible if tree.nodes[i]["tag"] == "table"]
    actual_tables = []
    for table in tables:
        rows = [i for i in tree.descendants(table) if tree.nodes[i]["tag"] == "tr"]
        cells = []
        for row in rows:
            values = []
            for cell in tree.descendants(row):
                if tree.nodes[cell]["tag"] not in {"td", "th"}:
                    continue
                content_paragraphs = [i for i in tree.descendants(cell)
                                      if tree.nodes[i]["tag"] in {"p", "h1", "h2", "h3", "h4", "h5", "h6"}]
                values.append("\n".join(tree.text(i, omit) for i in content_paragraphs)
                              if content_paragraphs else tree.text(cell, omit))
            cells.append(values)
        actual_tables.append(cells)
    check("original_table_rows_and_cells", actual_tables == [source["table"]["rows"]], actual_tables)

    images = [i for i in visible if tree.nodes[i]["tag"] == "img"]
    actual_images = []
    for i in images:
        attributes = tree.attr(i)
        src = attributes.get("src", "")
        parsed = urllib.parse.urlsplit(src)
        item = {"node": i, "src": src, "attributes": attributes}
        if parsed.scheme or parsed.netloc or parsed.query or parsed.fragment:
            item["binding"] = "UNQUALIFIED_NONLOCAL_RESOURCE"
        else:
            path = (html[0].parent / urllib.parse.unquote(parsed.path)).resolve()
            try:
                path.relative_to(preview_root.resolve())
                if not path.is_file() or path.stat().st_size > 32 * 1024 * 1024:
                    raise ValueError("Missing/oversized native image resource")
                data = path.read_bytes()
                item.update({"resource": str(path.relative_to(preview_root)),
                             "bytes": len(data), "sha256": sha(data)})
                matching = [m for m in source["media"] if m["sha256"] == item["sha256"]]
                item["exactOriginalMedia"] = matching[0] if len(matching) == 1 else None
                item["binding"] = "ENCODED_BYTES_EXACT" if len(matching) == 1 else \
                                  "UNQUALIFIED_REQUIRES_ORIGINAL_IMAGEIO_PIXEL_COMPARISON"
            except (ValueError, OSError) as error:
                item["binding"] = "UNQUALIFIED_LOCAL_RESOURCE"
                item["error"] = str(error)
        actual_images.append(item)
    check("original_image_count", len(images) == witness["rules"]["requiredImageCount"], actual_images)
    exact_media = [m.get("exactOriginalMedia", {}).get("part")
                   for m in actual_images if m.get("exactOriginalMedia")]
    media_complete = sorted(exact_media) == sorted(m["part"] for m in source["media"])
    check("original_image_content", True if media_complete else None,
          {"encodedExactParts": exact_media, "rule":
           "Different encoded representation is neither loss nor acceptance. Original ImageIO pixel comparison is required."})

    note_containers = []
    note_images = [m["node"] for m in actual_images
                   if (m.get("exactOriginalMedia") or {}).get("role") == "footnote"]
    body_images = [m["node"] for m in actual_images
                   if (m.get("exactOriginalMedia") or {}).get("role") == "body"]
    if len(valid_callouts) == 1 and len(note_images) == 1:
        target = valid_callouts[0]["targets"][0]
        current = target
        while current and current != body:
            descendants = set(tree.descendants(current))
            if tree.nodes[current]["tag"] in BLOCK and note_images[0] in descendants and \
                    not any(i in descendants for i in body_images):
                note_containers.append(current)
                break
            current = tree.nodes[current].get("parent", 0)
    if len(valid_callouts) != 1:
        note_value = False
    elif not media_complete:
        note_value = None
    else:
        note_value = len(note_containers) == 1
    body_image_order = None
    if len(body_images) == 1 and len(found[1]) == 1 and len(tables) == 1:
        body_image_order = max(tree.descendants(found[1][0])) < body_images[0] < tables[0]
    elif media_complete:
        body_image_order = False
    check("original_body_image_order", body_image_order,
          {"bodyParagraphMatches": found[1], "bodyImageNodes": body_images, "tableNodes": tables})
    check("footnote_original_content_reachable", note_value,
          {"containers": note_containers, "noteImageNodes": note_images,
           "bodyImageNodes": body_images})

    known_paragraphs = {x[0] for x in found if len(x) == 1}
    note_descendants = set().union(*(set(tree.descendants(i)) for i in note_containers))
    extra = []
    for paragraph in paragraph_text:
        i, text = paragraph["node"], paragraph["withoutProvenNoteCallout"]
        if i in known_paragraphs or not text or text.isspace():
            continue
        if i in note_descendants and text in ("1", "1 ", " 1", " 1 "):
            continue
        extra.append(paragraph)
    uncontained_text = []
    for i in visible:
        current = i
        contained = False
        while current:
            if current in paragraphs:
                contained = True
                break
            current = tree.nodes[current].get("parent", 0)
        if not contained:
            uncontained_text.extend({"node": i, "text": child["text"]}
                                    for child in tree.nodes[i]["children"]
                                    if "text" in child and child["text"] and not child["text"].isspace())
    check("no_unaccounted_readable_paragraphs", not extra and not uncontained_text,
          {"paragraphs": extra, "outsideParagraphs": uncontained_text})
    overall = "FAIL" if any(c["passed"] is False for c in checks) else \
              ("UNQUALIFIED" if any(c["passed"] is None for c in checks) else "PASS")
    return {"schema": "pinkha.native-docx-html-content.v1", "outcome": overall,
            "checks": checks, "nativeHTMLSHA256": sha(raw), "tree": tree.nodes,
            "nativeImages": actual_images, "originalWitness": witness,
            "scope": "Installed Apple QuickLook generated HTML content for one complete small original document",
            "limitations": ["HTML content is not paginated visual or Word acceptance.",
                            "No export/App/SDK/native test replay occurred.",
                            "Re-encoded media require genuine original ImageIO pixel comparison.",
                            "CSS typography/RTL glyph geometry and physical page layout remain separate."]}
