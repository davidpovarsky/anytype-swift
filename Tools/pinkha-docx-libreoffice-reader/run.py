#!/usr/bin/env python3
"""Read the unchanged original ZIP3 DOCX in one pinned, genuine LibreOffice.

This is a reader diagnostic. It never edits/repackages the DOCX, supplies hidden
replacement text, normalizes Unicode, or promotes a PDF conversion to Word/App
acceptance. Failed content/relationship checks are retained as failures.
"""
import argparse
import datetime
import hashlib
import io
import json
import os
import pathlib
import platform
import resource
import shutil
import signal
import subprocess
import time
import traceback
import zipfile

import fitz
from PIL import Image

ORIGINAL_DOCX_SHA = "1a228908d6f96122621395e1d0b84447088b32d3e768567fa3cc914468563f6d"
ORIGINAL_FIXTURE_SHA = "947c513554cab6472502d80fb25d3f67de5b4a4b1439f1ea68adc474a2c020dc"
ORIGINAL_WITNESS_SHA = "fa7ae7c15853be84f9091f019481f85f0d6603d8e646c62d3d42f034c3fc47a4"
EXPECTED_READER = "LibreOfficeDev 26.8.0.0.alpha0 2c87e51eeaa2b413ff4ae097b2705eea1995d8e5"
RSS_LIMIT = 1024 * 1024 * 1024
PROCESS_LIMIT = 50


def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def sha(path):
    h = hashlib.sha256()
    with pathlib.Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def dump(path, value):
    pathlib.Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def own_group(pgid):
    """Only the process group created by this controller; no foreign argv."""
    result = []
    for p in pathlib.Path("/proc").iterdir():
        if not p.name.isdecimal():
            continue
        try:
            fields = (p / "stat").read_text().rsplit(")", 1)[1].split()
            if int(fields[2]) != pgid:
                continue
            status = (p / "status").read_text().splitlines()
            rss = next((int(l.split()[1]) * 1024 for l in status if l.startswith("VmRSS:")), 0)
            result.append({"pid": int(p.name), "state": fields[0], "rss_bytes": rss})
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            continue
    return result


def execute(argv, out, name, timeout):
    record = {"argv": argv, "started": utc(), "timeout_seconds": timeout,
              "sampled_group_rss_limit": RSS_LIMIT, "sampled_group_process_limit": PROCESS_LIMIT, "samples": []}
    log = out / (name + ".log")
    with log.open("wb") as handle:
        child = subprocess.Popen(argv, stdout=handle, stderr=subprocess.STDOUT,
                                 start_new_session=True)
        record["pid"] = child.pid
        deadline = time.monotonic() + timeout
        stopped = None
        while child.poll() is None:
            group = own_group(child.pid)
            rss = sum(p["rss_bytes"] for p in group)
            record["samples"].append({"monotonic": time.monotonic(), "rss_bytes": rss,
                                      "pids": [p["pid"] for p in group]})
            if rss > RSS_LIMIT or len(group) > PROCESS_LIMIT or time.monotonic() >= deadline:
                stopped = "sampled_group_memory" if rss > RSS_LIMIT else ("sampled_group_process_count" if len(group) > PROCESS_LIMIT else "timeout")
                os.killpg(child.pid, signal.SIGTERM)
                try:
                    child.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    os.killpg(child.pid, signal.SIGKILL)
                break
            time.sleep(0.04)
        record["exit"] = child.wait()
        record["stopped"] = stopped
        record["finished"] = utc()
        record["own_group_after"] = own_group(child.pid)
        record["closure_verified"] = not record["own_group_after"]
    record["log_sha256"] = sha(log)
    record["sampled_group_peak_rss"] = max((x["rss_bytes"] for x in record["samples"]), default=0)
    dump(out / (name + "-phase.json"), record)
    if stopped or record["exit"] or not record["closure_verified"]:
        raise RuntimeError("Reader phase did not finish cleanly: " + name)
    return record


def as_list(rect):
    return [float(v) for v in rect]


def inspect_pdf(pdf, source_zip, witness, out):
    expected = witness["originalSource"]
    original_media = {}
    with zipfile.ZipFile(source_zip) as z:
        for media in expected["media"]:
            data = z.read(media["part"])
            image = Image.open(io.BytesIO(data)).convert("RGBA")
            original_media[media["role"]] = {**media, "rgba_sha256": digest(image.tobytes())}
    document = fitz.open(pdf)
    pages = []
    all_text = []
    links = []
    digits = []
    observed_images = []
    english_spans = []
    for number, page in enumerate(document):
        text = page.get_text("text", sort=False)
        all_text.append(text)
        raw = page.get_text("dict", sort=False)
        spans = [{k: s[k] for k in ["text", "font", "size", "flags", "color", "bbox"]}
                 for block in raw["blocks"] if block["type"] == 0
                 for line in block["lines"] for s in line["spans"]]
        english_spans.extend({**s, "page": number} for s in spans if s["text"] == expected["linkText"])
        for rect in page.search_for("1"):
            digits.append({"page": number, "bbox": as_list(rect)})
        page_links = []
        for item in page.get_links():
            value = {k: v for k, v in item.items() if k not in ["from", "to"]}
            value["page_index"] = number
            value["from"] = as_list(item["from"])
            if item.get("to") is not None:
                value["to"] = as_list(item["to"])
            page_links.append(value)
            links.append(value)
        for image_info in page.get_images(full=True):
            xref, mask = image_info[0:2]
            pix = fitz.Pixmap(document, xref)
            if pix.colorspace and pix.colorspace.n != 3:
                pix = fitz.Pixmap(fitz.csRGB, pix)
            if mask:
                pix = fitz.Pixmap(pix, fitz.Pixmap(document, mask))
            image = Image.frombytes("RGBA" if pix.alpha else "RGB", (pix.width, pix.height), pix.samples).convert("RGBA")
            encoded = document.extract_image(xref)
            record = {"page": number, "xref": xref, "mask": mask, "width": pix.width,
                      "height": pix.height, "rgba_sha256": digest(image.tobytes()),
                      "encoded_sha256": digest(encoded["image"]), "format": encoded["ext"],
                      "rects": [as_list(r) for r in page.get_image_rects(xref)]}
            (out / ("pdf-image-" + str(xref) + "." + encoded["ext"])).write_bytes(encoded["image"])
            observed_images.append(record)
        drawings = [{"rect": as_list(d["rect"]), "width": d.get("width"),
                     "color": d.get("color"), "fill": d.get("fill"), "closePath": d.get("closePath")}
                    for d in page.get_drawings()]
        pages.append({"number": number, "size": as_list(page.rect), "text": text,
                      "spans": spans, "links": page_links, "drawings": drawings})
    text = "\n".join(all_text)
    (out / "extracted-text.txt").write_text(text)
    tokens = [expected["title"], "עִיּוּן", expected["linkText"], "e\u0301", "😀", expected["table"]["rows"][0][0]]
    token_checks = [{"source": token, "found_exactly": token in text, "first_offset": text.find(token)} for token in tokens]
    matched = {role: [r for r in observed_images if r["width"] == m["width"] and r["height"] == m["height"]
                     and r["rgba_sha256"] == m["rgba_sha256"] and len(r["rects"]) == 1]
               for role, m in original_media.items()}
    digits = sorted(digits, key=lambda d: (d["page"], d["bbox"][1], d["bbox"][0]))
    upper, lower = (digits if len(digits) == 2 else [None, None])
    def overlaps(a, b):
        return fitz.Rect(a).intersects(fitz.Rect(b))
    def targets_near(link, target):
        return (target is not None and link.get("kind") == fitz.LINK_GOTO
                and link.get("page") == target["page"] and "to" in link
                and abs(link["to"][1] - target["bbox"][1]) <= 30)
    forward = [l for l in links if upper and l["page_index"] == upper["page"]
               and overlaps(l["from"], upper["bbox"]) and targets_near(l, lower)]
    # A real reader may make the native note content (here the exact original
    # JPEG) the return target's hit area. Requiring only the separate digit
    # incorrectly rejects an existing reciprocal link. Bound the extra region
    # to the uniquely matched original note image beside this exact note.
    note_return_regions = [lower["bbox"]] if lower else []
    if lower and len(matched["footnote"]) == 1 and matched["footnote"][0]["page"] == lower["page"]:
        note_return_regions.extend(r for r in matched["footnote"][0]["rects"]
                                   if abs(r[1] - lower["bbox"][1]) <= 40)
    backward = [l for l in links if lower and l["page_index"] == lower["page"]
                and any(overlaps(l["from"], r) for r in note_return_regions) and targets_near(l, upper)]
    note_image_near_note = bool(lower and len(matched["footnote"]) == 1
        and matched["footnote"][0]["page"] == lower["page"]
        and abs(matched["footnote"][0]["rects"][0][1] - lower["bbox"][1]) <= 40)
    checks = {
        "pdf_has_pages": len(pages) > 0,
        "all_original_unicode_tokens_exact_no_normalization": all(x["found_exactly"] for x in token_checks),
        "all_original_tokens_in_document_order": all(x["first_offset"] >= 0 for x in token_checks)
            and [x["first_offset"] for x in token_checks] == sorted(x["first_offset"] for x in token_checks),
        "external_link_target_exact": any(l.get("uri") == expected["linkTarget"] for l in links),
        "body_image_pixels_exact_and_drawn_once": len(matched["body"]) == 1,
        "footnote_image_pixels_exact_and_drawn_once": len(matched["footnote"]) == 1,
        "unique_body_and_note_callout_digits": len(digits) == 2,
        "footnote_image_located_by_note": note_image_near_note,
        "actual_forward_footnote_link": len(forward) == 1,
        "actual_reverse_footnote_link": len(backward) == 1,
        "english_bold_preserved": len(english_spans) == 1 and bool(english_spans[0]["flags"] & fitz.TEXT_FONT_BOLD),
    }
    result = {"checks": checks, "token_checks": token_checks, "pages": pages,
              "original_media": original_media, "observed_images": observed_images,
              "additional_pdf_image_objects_require_visual_review": [r for r in observed_images
                  if all(r["rgba_sha256"] != m["rgba_sha256"] for m in original_media.values())],
              "digits": digits, "forward": forward, "backward": backward,
              "note_return_regions": note_return_regions,
              "no_unicode_normalization": True, "no_pdf_text_replacement": True,
              "Word_acceptance": False, "whole_App_acceptance": False,
              "long_document_acceptance": False, "visual_review": "PENDING"}
    dump(out / "content-observation.json", result)
    return result


def main():
    parser = argparse.ArgumentParser()
    for name in ["input", "fixture", "witness", "output", "source-commit", "source-sha256"]:
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args()
    source = pathlib.Path(__file__).resolve()
    input_path, fixture, witness_path = (pathlib.Path(x).resolve() for x in [args.input, args.fixture, args.witness])
    out = pathlib.Path(args.output).resolve()
    out.mkdir(exist_ok=False)
    report = {"schema": "pinkha.original-docx-libreoffice-reader.v1", "started": utc(),
              "source_commit": args.source_commit, "source_sha256": args.source_sha256,
              "host": platform.node(), "platform": platform.platform(),
              "status": "PREPARING", "native_phases": [], "reader": EXPECTED_READER,
              "Word_acceptance": False, "whole_App_acceptance": False}
    bound = [source, input_path, fixture, witness_path]
    before = {str(p): {"bytes": p.stat().st_size, "sha256": sha(p)} for p in bound}
    dump(out / "inputs-before.json", before)
    try:
        assert sha(source) == args.source_sha256
        assert sha(input_path) == ORIGINAL_DOCX_SHA and input_path.stat().st_size == 15471
        assert sha(fixture) == ORIGINAL_FIXTURE_SHA
        assert sha(witness_path) == ORIGINAL_WITNESS_SHA
        witness = json.loads(witness_path.read_text())
        assert witness["artifact"]["sha256"] == ORIGINAL_DOCX_SHA
        assert witness["artifact"]["sourceFixtureSHA256"] == ORIGINAL_FIXTURE_SHA
        with zipfile.ZipFile(input_path) as z:
            expected = witness["nativeExport"]["originalPackageParts"]
            members = z.infolist()
            files = [i for i in members if not i.is_dir()]
            directories = [i for i in members if i.is_dir()]
            assert len(z.namelist()) == len(set(z.namelist())) == 17
            assert len(files) == 12 and {i.filename for i in files} == set(expected)
            assert {i.filename for i in directories} == {"customXml/", "_rels/", "word/", "word/_rels/", "word/media/"}
            assert all(i.file_size == 0 and i.CRC == 0 for i in directories)
            assert all(digest(z.read(name)) == h for name, h in expected.items())
            report["original_zip_members"] = {"files": 12, "empty_directories": 5, "all_part_hashes_exact": True}
        program = shutil.which("soffice")
        assert program and os.environ.get("CODEX_PRIMARY_RUNTIME_ROOT") in str(pathlib.Path(program).resolve())
        version = subprocess.run([program, "--version"], capture_output=True, text=True, timeout=15)
        assert version.returncode == 0 and version.stdout.strip() == EXPECTED_READER
        report["version_stdout"] = version.stdout
        native_dir = pathlib.Path(os.environ["CODEX_PRIMARY_RUNTIME_ROOT"]) / "dependencies/native/libreoffice-headless/libreoffice/program"
        tools = [pathlib.Path(program)] + [native_dir / p for p in ["soffice", "soffice.bin", "oosplash", "libmergedlo.so"]]
        tool_bindings = {str(p): {"sha256": sha(p), "bytes": p.stat().st_size} for p in tools if p.is_file()}
        assert (native_dir / "soffice.bin").is_file()
        dump(out / "installed-reader-bindings.json", tool_bindings)
        profile = out / "profile"
        profile.mkdir()
        phase = execute([program, "--headless", "-env:UserInstallation=" + profile.as_uri(),
                         "--convert-to", "pdf:writer_pdf_Export", "--outdir", str(out), str(input_path)],
                        out, "reader", 120)
        report["native_phases"].append(phase)
        pdf = out / (input_path.stem + ".pdf")
        assert pdf.is_file() and pdf.stat().st_size > 0
        observation = inspect_pdf(pdf, input_path, witness, out)
        render = shutil.which("pdftoppm")
        assert render
        report["native_phases"].append(execute([render, "-r", "110", "-png", str(pdf), str(out / "page")], out, "render", 60))
        report["checks"] = observation["checks"]
        report["page_count"] = len(observation["pages"])
        report["pdf"] = {"bytes": pdf.stat().st_size, "sha256": sha(pdf)}
        report["reader_bindings_stable"] = all(sha(p) == v["sha256"] for p, v in tool_bindings.items())
        assert report["reader_bindings_stable"]
        report["status"] = "MECHANICAL_READER_CHECKS_PASS_VISUAL_PENDING" if all(report["checks"].values()) else "ACTUAL_READER_CONTENT_FAILURES_RETAINED"
    except Exception:
        report["status"] = "CONTROLLER_OR_READER_FAILURE"
        report["exception"] = traceback.format_exc()
    after = {str(p): {"bytes": p.stat().st_size, "sha256": sha(p)} for p in bound}
    report["inputs_unchanged"] = before == after
    # Keep real phase closure even when execute() raises before returning.
    phases = [json.loads(p.read_text()) for p in sorted(out.glob("*-phase.json"))]
    report["native_phases"] = phases
    report["all_started_native_groups_closed"] = all(p["closure_verified"] for p in phases)
    if not report["all_started_native_groups_closed"]:
        report["status"] = "OWN_PROCESS_CLOSURE_PENDING_DO_NOT_RELEASE"
    dump(out / "inputs-after.json", after)
    report["ended"] = utc()
    report["kernel_children_maxrss_kib_cumulative"] = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    dump(out / "receipt.json", report)
    print(json.dumps({k: report[k] for k in ["status", "ended", "inputs_unchanged"]} | {"checks": report.get("checks"), "exception": report.get("exception")}))
    return 0 if report["status"] == "MECHANICAL_READER_CHECKS_PASS_VISUAL_PENDING" and report["inputs_unchanged"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
