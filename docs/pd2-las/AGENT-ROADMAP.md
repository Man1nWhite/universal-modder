# Agent Implementation Roadmap & Specification

> **Status: complete — kept as the record of how the waves were specified, not as work to pick up.**
> All three waves shipped: Waves 1 and 2 landed `ZERO-BYTE-IMPACT`, and Wave 3 rebuilt
> `Miranda_Custom_over_Hila_GLB.zip` and `Geralt_VO_over_Rust.zip` under D121
> (`tools/pd2-las/MODLOG.md`, 2026-11-30). **Read the spec for the reasoning, not for the file
> list.** Several files this roadmap names as work items have since been renamed or pruned:
> `tools/hila_voice_clips.py` and `tools/build_hila_stream_mod.py` (T6) became `tools/vo/` in D131,
> `tests/test_hila_voice_picks.py` with them, and `dist/Miranda/Miranda_Custom_over_Hila_GLB.zip`
> (T13) was retired in D127. A live task list would be stale the day it was written; this one is
> dated, which is why it is allowed to describe the tree it was written against.

> **How to use this document (as it was written):** Hand one **Wave** at a time to an agent (e.g., *"Implement Wave 1 from this spec and run all verification gates"*). Wave 1 and Wave 2 are strictly **`ZERO-BYTE-IMPACT`** (none of the 7 shipped ZIPs in `dist/` may change by a single byte). Wave 3 rebuilds only the two explicitly named ZIPs.

## Global Agent Guardrails (Read Before Any Edit)
1. **Environment:** Linux x86-64, Python 3.11+ inside `.venv/`. Always run `make -sC tools/pd2-las status` first.
2. **Never break meta-tests:**
   * `AGENTS.md` must stay **`<= 5000` bytes**, contain **no** triple-backtick code blocks, and never name `recover_env.sh`/`extract_2b.py`.
   * `tools/pd2-las/README.md` must stay **`<= 130` lines**, keep the exact 6 `##` headers (`Status`, `Commands`, `File map`, `Do not`, `Next`, `Further reading`), contain **no dates** (`YYYY-MM-DD`) in prose outside backticks, **no** 40+ hex digests, list every `.py` file in `tools/pd2-las/` in `## File map`, and **never** mention `HANDOFF.md` inside `## Next`.
   * Never quote pack byte sizes, 12-char SHA-256 prefixes, or test counts in `AGENT_DOCS` (`test_agent_docs.py`).
   * Never change existing `pytest.skip(...)` reason strings without updating `tools/pd2-port/check_skip_budget.py` (`test_skip_budget.py` fails on both unbudgeted AND unused reasons).
   * If adding a `DECISIONS.md` entry (`D121+`), add its link in `**Index.**` matching GitHub's heading slug, use `### D<n> — ...` inside an existing topic section, and include `**Decided:**`, `**Decision:**`, and `**Status:**`.
3. **Final gate for every Wave:**
   ```sh
   make -sC tools/pd2-las green
   make -sC tools/pd2-las fresh
   ```
   For Waves 1 and 2, `git status --short dist/` **must be empty** and `make -sC tools/pd2-las status` must show `"is": "tracked"` for every pack.

---

## Wave 1 — High-Value Bug Fixes & Test Integrity (`ZERO-BYTE-IMPACT`)

### T1 — Fix `build_bunny_body_mod.py` crash on `--out` outside `dist/`
* **Priority:** P0 | **Byte impact:** `ZERO-BYTE-IMPACT`
* **File:** `tools/pd2-las/build_bunny_body_mod.py` (lines 405–409)
* **Problem:** Passing `--out build/OfficeSuite_over_Bunny.zip` (the exact example in the module docstring) passes `None` as `repo` to `write_pack_checksum(pack, repo)`, which calls `repo.resolve()` and crashes with `AttributeError`.
* **Spec:**
  1. Replace lines 406–409 with:
     ```python
     sha = write_pack_checksum(out_resolved, ROOT)
     ```
     (`pack_checksum.write_pack_checksum` already emits a portable basename-only `.sha256` when `pack` is outside `ROOT / "dist"`.)
* **Tests:** In `tests/test_bunny_body_mod.py`, add a unit test that invokes `build_bunny_body_mod.main(["--out", str(tmp_path / "scratch.zip")])` (with `build_members` monkeypatched to return `{"a/test.txt": b"ok"}` and `determinism.enter` no-op'd) and asserts both `scratch.zip` and portable `scratch.zip.sha256` (ending in `  scratch.zip\n`) exist and pass `verify_checksum(..., portable=True)`.
* **Verify:** `.venv/bin/python -m pytest tests/test_bunny_body_mod.py`

---

### T2 — Fix `check_decisions_index.py` ignoring 3-digit decision citations (`D100`–`D120+`)
* **Priority:** P0 | **Byte impact:** `ZERO-BYTE-IMPACT`
* **File:** `tools/check_decisions_index.py` (line 45)
* **Problem:** `CITE = re.compile(r"(?<![A-Za-z0-9])D(\d{1,2})(?![0-9A-Za-z])")` only checks 1–2 digit numbers. Every citation to `D100`–`D120+` (and any broken 3-digit citation) is silently ignored.
* **Spec:**
  1. Change `CITE` to:
     ```python
     CITE = re.compile(r"(?<![A-Za-z0-9])D(\d+)(?![0-9A-Za-z])")
     ```
  2. Run `python tools/check_decisions_index.py`. If any real broken `D100+` citation exists in live docs/tools/tests, fix the broken citation. If any non-decision token (e.g., a binary/model ID) causes a false positive, handle it cleanly in `_citable()` and document why.
* **Tests:** In `tests/test_decisions_index.py`, add a unit test verifying `record.CITE.findall("See D99, D120, D999, D3D9, 0xD100")` returns `["99", "120", "999"]` (after `_citable()`).
* **Verify:** `.venv/bin/python tools/check_decisions_index.py && .venv/bin/python -m pytest tests/test_decisions_index.py`

---

### T3 — Fix `tmc_export.py` GLB header length on unpadded buffers & hardcoded `171`
* **Priority:** P0 | **Byte impact:** `ZERO-BYTE-IMPACT`
* **File:** `tools/pd2-las/tmc_export.py` (`Glb.build`, `main`)
* **Problem:**
  1. `Glb.build()` computes `total = 12 + 8 + len(js) + 8 + len(self.buf)` **before** 4-byte padding `self.buf`, producing a corrupt GLB header (`total != len(file)`) whenever the last bufferView isn't 4-byte aligned.
  2. `main()` hardcodes `171` for `ibm_acc` count instead of `tm.node_count` (line 154) and casts `joints` to `np.uint8` unconditionally (line 183).
* **Spec:**
  1. In `Glb.build()`, pad `self.buf` to a multiple of 4 **before** setting `gltf["buffers"] = [{"byteLength": len(self.buf)}]` and computing `total`:
     ```python
     def build(self, json_dict: dict) -> bytes:
         self._pad(4)
         gltf = json_dict
         gltf["buffers"] = [{"byteLength": len(self.buf)}]
         gltf["bufferViews"] = self.views
         gltf["accessors"] = self.accessors
         js = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
         while len(js) % 4:
             js += b" "
         total = 12 + 8 + len(js) + 8 + len(self.buf)
         out = struct.pack("<4s2I", b"glTF", 2, total)
         out += struct.pack("<2I", len(js), 0x4E4F534A) + js
         out += struct.pack("<2I", len(self.buf), 0x004E4942) + bytes(self.buf)
         return out
     ```
     *(Keeping `buffers[0].byteLength == len(self.buf)` preserves the assertion `assert blen == js["buffers"][0]["byteLength"]` in `test_model_to_glb.py` and `test_miranda_glb_pack.py`, and is byte-identical when already 4-byte aligned.)*
  2. In `main()`, replace `171` with `tm.node_count`.
  3. In `main()`, use `(USHORT, np.uint16)` for `JOINTS_0` if `tm.node_count > 256`, else keep `(UBYTE, np.uint8)`.
* **Tests:** In `tests/test_build_path_modules.py`, add a parametrized test (`payload_len` in `[1, 2, 3, 4]`) calling `Glb.add_view(b"x" * n, None)` + `Glb.build(...)` asserting `struct.unpack_from("<I", data, 8)[0] == len(data)`, `len(data) % 4 == 0`, and `bin_len == doc["buffers"][0]["byteLength"]`.
* **Verify:** `.venv/bin/python -m pytest tests/test_build_path_modules.py tests/test_model_to_glb.py tests/test_miranda_glb_pack.py`

---

### T4 — Fix `status.py` missing `bunny` build inputs (`INPUTS`) & `.dist-info` parsing
* **Priority:** P1 | **Byte impact:** `ZERO-BYTE-IMPACT`
* **File:** `tools/pd2-las/status.py` (`INPUTS`, `venv_versions`)
* **Problem:** `INPUTS` omits the 2B template models (`references/templates/2b/{2b,fps_2b}.model`), `references/templates/Outfit for Honoka-109-1-1-1628020933.zip`, and the 10 non-overridden `references/honoka/L_*.dds` garment maps read by `build_honoko2_dae.py`. If any are missing, `status` still reports `"inputs": true, "ready": true` while `make bunny` fails (the exact D117 regression).
* **Spec:**
  1. Add to `INPUTS` in `tools/pd2-las/status.py`:
     - `"references/templates/2b/2b.model"`
     - `"references/templates/2b/fps_2b.model"`
     - `"references/templates/Outfit for Honoka-109-1-1-1628020933.zip"`
     - `"references/honoka/L_3.dds"`, `"L_4.dds"`, `"L_8.dds"`, `"L_14.dds"`, `"L_15.dds"`, `"L_17.dds"`, `"L_18.dds"`, `"L_20.dds"`, `"L_21.dds"`, `"L_24.dds"`
  2. In `venv_versions()` (line 118), change `.partition("-")` to `.rpartition("-")` so hyphenated dist-info names parse safely.
* **Tests:** In `tests/test_pd2_las_status.py`, verify `test_status_only_names_inputs_and_targets_that_exist` passes, and add a test confirming `status.collect()["env"]["inputs"]` becomes `False` when `references/templates/2b/2b.model` is absent in a `tmp_path` checkout.
* **Verify:** `.venv/bin/python -m pytest tests/test_pd2_las_status.py tests/test_agent_docs.py`

---

### T5 — Fix `build_arivus_v2_mod.py --check` mutating `dist/` on disk
* **Priority:** P1 | **Byte impact:** `ZERO-BYTE-IMPACT`
* **Files:** `tools/build_arivus_v2_mod.py`, `tools/pd2-las/arivus_v2_from_blend.py` (comments only)
* **Problem:**
  1. `build_arivus_v2_mod.py --check` claims `"rebuild into memory and compare with the tracked bytes, writing nothing"`, but actually calls `build()`, overwriting `dist/Arivus/Arivus_over_Hoxton_v2.zip` and its `.sha256` on disk.
  2. `read_mesh()` omits `"corner_normals"`, so `scene_parts()` always uses `face_normals()` while its docstring claims it uses scene corner normals. **Do NOT change `read_mesh()` to pass `corner_normals`** (that would alter the shipped game mod's bytes). Instead, update the docstring/comment in `scene_parts()` to accurately record that `face_normals()` is what the shipped pack uses.
  3. Fix the stale comment in `arivus_v2_from_blend.py:219` (`1e-4 cm` -> `1e-5 cm`). Do **not** alter `as_document()` JSON keys/values (that would make `arivus_v2_from_blend.py --check` mark `head_v2.json` stale).
* **Spec:**
  1. Change `build(out_path: Path = PACK) -> Path` in `tools/build_arivus_v2_mod.py` to pass `[out_path]` to `v1.build_arivus_hoxton_mod(...)`.
  2. In `main()` when `args.check` is True, build into `Path(td) / PACK.name` inside `tempfile.TemporaryDirectory()`, compare `before == rebuilt.read_bytes()`, and **never** touch `PACK` or `PACK.sha256`.
  3. Update `scene_parts()` docstring to note that `read_mesh()` omits `corner_normals` so the shipped pack deterministically derives area-weighted `face_normals` (preserving D101/D102 bytes).
* **Tests:** In `tests/test_arivus_v2.py`, add a test calling `bav2.main(["--check"])` (or asserting `PACK.stat().st_mtime_ns` is unchanged when mocked/run) to verify `--check` never writes to `dist/`.
* **Verify:** `.venv/bin/python -m pytest tests/test_arivus_v2.py` and `.venv/bin/python tools/build_arivus_v2_mod.py --check` (confirm `git status --short dist/` is clean).

---

### T6 — Fix `hila_voice_clips.py` crash in `manifest_rows()` & `build_hila_stream_mod.py` cleanup
* **Priority:** P1 | **Byte impact:** `ZERO-BYTE-IMPACT`
* **Files:** `tools/hila_voice_clips.py` (lines 342–360), `tools/build_hila_stream_mod.py` (lines 176–238)
* **Problem:**
  1. `hila_voice_clips.py:343` unpacks `path, idx, a, b, _score = piece`, but `pick_piece_for_slot()` returns `((path, idx, a, b), sc)` (a 2-tuple). Any unpicked slot crashes with `ValueError`. Also `b` can be `None` (causing `TypeError` on `b - a` and `f"{b:.3f}"`).
  2. `build_hila_stream_mod.py` declares `--source-dir` (unused) and leaks `tempfile.TemporaryDirectory(...)` without a `with` context manager.
* **Spec:**
  1. In `tools/hila_voice_clips.py:manifest_rows()`:
     ```python
     (path, idx, a, b), _score = pick_piece_for_slot(slot, "", oggs, splits, used)
     ```
     And guard `b is None`: treat `heard = 0.0` and format `b_str = f"{b:.3f}" if b is not None else ""`.
  2. In `tools/build_hila_stream_mod.py:main()`:
     - Wrap `with tempfile.TemporaryDirectory(prefix="hila_stream_") as work:` around the build body so temp files are deterministically cleaned up.
     - Wire `--source-dir`: if `args.source_dir` is provided, resolve matching filenames from `args.source_dir.rglob("*")` first and only extract remaining `wanted` files from the archives.
* **Tests:** In `tests/test_hila_voice_picks.py`, add a unit test calling `vo.manifest_rows()` with one unpicked slot (both with and without a split entry) asserting no crash and valid CSV rows.
* **Verify:** `.venv/bin/python -m pytest tests/test_hila_voice_picks.py tests/test_hila_stream_pack.py`

---

### T7 — Harden Source-engine binary readers (`source_model.py`, `vpk.py`, `gma.py`, `vtf.py`)
* **Priority:** P1 | **Byte impact:** `ZERO-BYTE-IMPACT`
* **Files:** `tools/pd2-las/source_model.py`, `tools/pd2-las/vpk.py`, `tools/pd2-las/gma.py`, `tools/pd2-las/vtf.py`
* **Spec:**
  1. **`source_model.py`:**
     - Fix `_cstr()` to use `end = buf.find(b"\x00", off)` and raise `SourceModelError` if `end < 0`.
     - Fix `_read_vtx_meshes()` bounds checks to include `go` and reject negative offsets:
       `if vert_off < 0 or go + vert_off + num_verts * VTX_VERTEX_STRIDE > len(vtx): raise SourceModelError(...)`
       `if index_off < 0 or go + index_off + num_indices * 2 > len(vtx): raise SourceModelError(...)`
     - Deduplicate `_read_vtx_meshes_all_models()` by delegating to `_read_vtx_meshes(vtx, out, all_models=True)` so both paths share all bounds checks.
  2. **`vpk.py`:**
     - In `_parse_tree()`: bound `cstr()` search (`data.find(b"\x00", pos, self._data_start)`) and entry check (`pos + 18 > self._data_start`).
     - Handle Valve's extensionless file convention (`ext == " "`): `ext_part = "" if ext in ("", " ") else f".{ext}"`.
     - In `_safe_rel_path()`: if `not parts`, raise `VpkError(f"unsafe entry path: {path!r}")`.
  3. **`gma.py`:**
     - In `_safe_rel_path()`: if `not parts`, raise `GmaError(f"unsafe entry path: {path!r}")`.
  4. **`vtf.py`:**
     - Add `12: "BGRA8888"` to `FORMAT_NAMES`.
     - In `parse_vtf()`: reject `width < 1 or height < 1` with `VtfError("invalid VTF dimensions")`.
* **Tests:**
  - `tests/test_source_model.py`: add tests for truncated VTX at non-zero `go`, unterminated `_cstr`, and `all_models=True` walking all bodygroup models.
  - `tests/test_gma.py` / `tests/test_inspect_textures.py`: add tests for empty/dot paths (`""`, `"."`) raising `GmaError`/`VpkError`, VPK extensionless `" "` files, `vtf.FORMAT_NAMES[12] == "BGRA8888"`, and 0×0 VTF raising `VtfError`.
* **Verify:** `.venv/bin/python -m pytest tests/test_source_model.py tests/test_gma.py tests/test_inspect_textures.py tests/test_reader_fuzz.py`

---

### T8 — Fix dead skip & flawed/vacuous tests (`test_pd2_build_caches.py`, `test_voiceline_sheet_import.py`, `test_tools_validation.py`)
* **Priority:** P1 | **Byte impact:** `ZERO-BYTE-IMPACT`
* **Files:** `tests/test_pd2_build_caches.py`, `tools/pd2-port/check_skip_budget.py`, `tests/test_voiceline_sheet_import.py`, `tests/test_tools_validation.py`
* **Problem:**
  1. `test_pd2_build_caches.py:42` (`test_the_tracked_models_are_what_the_archive_holds`) skips permanently whenever `2b.rar` is absent (`2b.rar` was permanently deleted in D115/D117), even though its body never touches `2b.rar` — it only verifies the tracked `2b.model`/`fps_2b.model` SHA-256 digests!
  2. `test_voiceline_sheet_import.py:88` writes a temp file into tracked `tests/fixtures/_pipe_sheet.csv` instead of using `tmp_path`.
  3. `test_tools_validation.py` has vacuous assertions (`assert result is None or isinstance(result, str)`, ANSI test without ANSI codes, `try ... except ValueError: pass` in `test_dist_paths_consistency`).
* **Spec:**
  1. In `tests/test_pd2_build_caches.py`, remove the `if not extract_2b.RAR.is_file(): pytest.skip(...)` lines so the test actively verifies `extract_2b.ready()` and both SHA-256 digests on every run.
  2. Run `grep -rn "the 2B reference archive is not in this checkout" tests/ tools/`. If no other test uses that skip reason, remove it from `ALLOWED` in `tools/pd2-port/check_skip_budget.py`.
  3. In `tests/test_voiceline_sheet_import.py`, accept `tmp_path` in `test_a_pipe_table_is_read_like_the_export(tmp_path)` and write to `tmp_path / "_pipe_sheet.csv"`.
  4. In `tests/test_tools_validation.py`:
     - Remove the `try/except` in `test_dist_paths_consistency` so unknown packs actually fail.
     - Put real ANSI codes (`\x1b[33m...\x1b[0m`) into `test_check_skip_budget_validate_report_handles_ansi` and assert `result is None` (passes).
     - In `test_check_skip_budget_summary_variations`, assert `result is None` for `"5 passed in 0.3s"` and assert the expected error string (not a tautology) for reports missing `-rs` details.
* **Verify:** `.venv/bin/python -m pytest tests/test_pd2_build_caches.py tests/test_skip_budget.py tests/test_voiceline_sheet_import.py tests/test_tools_validation.py`

---

## Wave 2 — Build-Speed Optimizations, Cleanup & Doc Accuracy (`ZERO-BYTE-IMPACT`)

### T9 — Eliminate 3x redundant `.xps` binary parsing & vectorize fixed-weight XPS loading
* **Priority:** P2 | **Byte impact:** `ZERO-BYTE-IMPACT`
* **Files:** `tools/pd2-las/xps.py`, `tools/pd2-las/xps_import.py`, `tools/pd2-las/xps_head_plans.py`, `tools/build_xps_head_mods.py`, `tools/xps_head_preview.py`
* **Problem:** Building `Miranda_Custom_over_Hila` parses the entire binary `.xps` file 3 separate times (`build_parts`, `dress_cards`, `_normal_atlas`) and re-opens the `.zip` per texture. `xps.py` also parses every vertex with a Python `for v in range(vertex_count)` loop.
* **Spec:**
  1. Keep `XpsScene`'s `ZipFile` handle cached (or add a `close()`/`__enter__`/`__exit__` context manager) so `scene.texture()` does not re-open and re-parse the ZIP central directory on every lookup.
  2. Add an optional `scene: xi.XpsScene | None = None` parameter to `plans.build_parts(plan, scene=None)`, `builder.dress_cards(images, art, scenes=None)`, and `builder._normal_atlas(plan, images, scene=None)`. In `build_geralt_armor()`, `build_miranda_custom()`, and `xps_head_preview.py`, open `scene = plan.scene_object()` **once** and pass it through.
  3. In `xps.py:read_bytes()`, when `not variable_weights` and `not has_tangents` and `bone_count > 0` (the Geralt v2.15 path), decode the whole vertex buffer in one vectorized `np.frombuffer(..., dtype=np.dtype(...))` slice instead of looping in Python. Preserve exact NaN/zero-normal repair order.
* **Verify:** `.venv/bin/python -m pytest tests/test_xps_heads.py` and `.venv/bin/python tools/pd2-las/fresh.py check --builders xps_heads` (must report `same` for both packs).

---

### T10 — Pipeline & CI Speedups (`wwise_ima.py`, `diesel_model.py`, `fresh.py`, `build_vo_master.py`)
* **Priority:** P2 | **Byte impact:** `ZERO-BYTE-IMPACT`
* **Files:** `tools/pd2-las/wwise_ima.py`, `tools/pd2-las/diesel_model.py`, `tools/pd2-las/fresh.py`, `tools/build_vo_master.py`
* **Spec:**
  1. **`wwise_ima.py` (~20% faster ADPCM encoding):** In `_encode_channel()` / `_candidates()`, candidate 0 (`np.zeros_like(estimate)`) and candidate 1 (`previous=np.zeros(...)`) are identical all-zero arrays, running `_run()` twice redundantly on every block. Drop the duplicate zero candidate (4 runs instead of 5). Because `argmin` breaks ties by earliest index, output bytes are mathematically bit-identical.
  2. **`diesel_model.py` (faster model patching/re-encoding):** Keep `diesel_model.py` stdlib-only. In `encode_geometry()` and `decode_geometry()`, replace per-vertex `struct.pack("<fff", *v)` / `struct.unpack_from(...)` Python loops with `struct.pack(f"<{3 * vert_count}f", *itertools.chain.from_iterable(...))` and `struct.iter_unpack(...)` on a `memoryview` slice.
  3. **`fresh.py` (DAG scheduling):** Replace the synchronous wave loop in `run_builders()` with a single `ThreadPoolExecutor(max_workers=workers)` using `concurrent.futures.wait(..., return_when=FIRST_COMPLETED)` so `glb` starts immediately when `xps_heads` finishes instead of waiting for `bunny`/`voices_stream`.
  4. **`build_vo_master.py` (pure `--check`):**
     - In `tab_bodhi()`, read `Bodhi Voicelines.xlsx` from memory via `openpyxl.load_workbook(io.BytesIO(z.read("Bodhi Voicelines.xlsx")), data_only=True)` instead of extracting to `build/vo-master/bodhi-extract`.
     - Pass `out_dir: Path = OUT_DIR, out_xlsx: Path = OUT_XLSX` as explicit parameters to `build_all()` instead of mutating module globals inside `check()`.
* **Verify:**
  ```sh
  .venv/bin/python -m pytest tests/test_wwise_ima.py tests/test_diesel_model.py tests/test_determinism.py
  .venv/bin/python tools/build_vo_master.py --check
  make -sC tools/pd2-las fresh
  ```
  Every tracked ZIP must report `same`.

---

### T11 — Small Hygiene & Preview Fixes (`render_mod_previews.py`, `model_to_glb.py`, `build_honoko2_dae.py`, `xps_import.py`)
* **Priority:** P2 | **Byte impact:** `ZERO-BYTE-IMPACT` (updates 2 tracked render PNGs if re-rendered)
* **Files:** `tools/render_mod_previews.py`, `tools/pd2-las/model_to_glb.py`, `tools/pd2-las/build_honoko2_dae.py`, `tools/pd2-las/xps_import.py`
* **Spec:**
  1. **`render_mod_previews.py`:**
     - In `render_bunny_posed_audit_sheet()` (line 297), replace the grey-clay stand-in `l_df = np.full(...)` with `l_df = h_df` (Miranda's hair/lash cards live in the bottom half of the same `_head_df` 2048² atlas). Re-render `officesuite_over_bunny_posed_sheet.png` and `all_renders_sheet.png` via `.venv/bin/python tools/render_mod_previews.py` and verify `pytest tests/test_render_rules.py`.
     - Remove unused `CHEST_VIEWS` / `CHEST_POLAR_VIEWS` constants and duplicate `import sys as _dist_sys` (line 33).
     - **Do NOT alter** `out_dir = args.out or ROOT / "docs" / "renders"`, `--unified`, or `UNIFIED_PATHS` keys (`test_render_rules.py` pins them).
  2. **`model_to_glb.py`:** Add `close()`, `__enter__()`, and `__exit__()` to `Source` so `self._zip` is deterministically closed; wrap `Source(...)` in `with` inside `main()` and `build_glb_pack.py`.
  3. **`build_honoko2_dae.py`:** Audit `tpp_mf` via `bm.audit_model(tpp_mf)` (not only `fps_mf`), and pass `fps_mf` directly to `bm.audit_model(fps_mf)` instead of writing/unlinking `.officesuite_fps_audit_tmp.model`.
  4. **`xps_import.py`:** Remove unused `_fold_uvs()` (lines 138–146) after confirming with `grep -rn "_fold_uvs" tools/ tests/` that nothing calls it.
* **Verify:** `.venv/bin/python -m pytest tests/test_render_rules.py tests/test_xps_heads.py tests/test_model_to_glb.py`

---

### T12 — Documentation Drift & Mojibake Cleanup
* **Priority:** P3 | **Byte impact:** `ZERO-BYTE-IMPACT`
* **Files:** `tools/pd2-las/README.md`, `AGENTS.md`, `docs/pd2-las/ADD-A-PACK.md`, `tools/tasks.py`, `tools/README.md`, `tools/pd2-las/status.py`, `docs/pd2-las/honoka-tmc-format.md`, `tools/pd2-las/build_honoko2_dae.py`, `tools/pd2-las/packs.py`
* **Spec:**
  1. **`tools/pd2-las/README.md`:** Fix UTF-8 mojibake (`‚Äî` → `—`, `¬≤` → `²`, `‚Üí` → `→`, `‚Äì` → `–`, `–ì–æ–ª–æ—Å –õ–æ—É—Å–æ–Ω.7z` → `Голос Лоусон.7z`). Keep `<= 130` lines, same 6 `##` headers, no dates in prose, and do NOT mention `HANDOFF.md` in `## Next`.
  2. **`AGENTS.md`:** On line 40, replace `scratch in build/` with `diagnostics in docs/renders/pd2-las/diagnostics/ (D110)` (resolving D110 contradiction while staying under the 5,000-byte `START_BUDGET`).
  3. **`docs/pd2-las/ADD-A-PACK.md`:** Replace nonexistent `las_outfit_pack.write_zip` (line 19) with `las_outfit_pack.zip_bytes` / `las_outfit_pack.zip_pack`.
  4. **Stale `build` target examples (retired in D104):** Update `python tools/tasks.py build` in `tools/tasks.py:8` and `tools/README.md:7`, and `status.py build` in `tools/pd2-las/status.py:6`, to `bunny`.
  5. **`docs/pd2-las/honoka-tmc-format.md`:** Update lines 191–205 so it no longer claims the Honoka TMC archive is deleted (restored in D117) and update `tmc_las.cut_group_at_wrists()` to `tmc_las.clip_group_at_palm_bases()`.
  6. **Stale docstrings:**
     - `tools/pd2-las/build_honoko2_dae.py:676`: `--out` help `(default: dist/Miranda)` → `(default: build/honoko2/dist)`.
     - `tools/pd2-las/packs.py:11`: replace retired `heads` / Ada+Geralt example with `xps_heads` (two XPS heads).
* **Verify:**
  ```sh
  .venv/bin/python -m pytest tests/test_agent_docs.py tests/test_pd2_las_status.py tests/test_pack_paths_resolve.py tests/test_links.py tests/test_docs_index.py
  ```

---

## Wave 3 — Pack-Rebuilding Bug Fixes (`REBUILDS-PACK`)

> **Important:** Wave 3 intentionally rebuilds and updates the tracked `.zip` + `.zip.sha256` for the two affected packs below, and appends a new `DECISIONS.md` entry (`D121`) + `MODLOG.md` note.

### T13 — Fix `model_to_glb.py` skinning matrices & joint names; rebuild `Miranda_Custom_over_Hila_GLB.zip`
* **Priority:** P0 | **Byte impact:** `REBUILDS-PACK` (`dist/Miranda/Miranda_Custom_over_Hila_GLB.zip` only; **zero** game-mod bytes change)
* **Files:** `tools/pd2-las/model_to_glb.py`, `tests/test_model_to_glb.py`, `tests/test_miranda_glb_pack.py`, `dist/Miranda/Miranda_Custom_over_Hila_GLB.zip{,.sha256}`, `docs/pd2-las/DECISIONS.md`, `tools/pd2-las/MODLOG.md`
* **Problem:**
  1. `TO_GLTF` is stored transposed relative to Diesel's row-vector convention (`verts` transposes it via `@ TO_GLTF[:3,:3].T`, while `joint_node()` does not), and `joint_node()` multiplies only on one side (`W_d @ TO_GLTF`, `FROM_GLTF @ IB_d`) without conjugating. Result: every joint node in the exported GLB has `0.01` scale and lands at `(x, -z, +y) / 100` (upside-down, 1.67 m underground instead of +1.67 m at the head), and rotating any joint in Blender swings the mesh around an underground pivot.
  2. `joint_node()` looks up `unit.names.get(bone_id, ...)` using the `uint32` section ID instead of the `OBJECT3D`'s `uint64 name_hash`, so all 4 joints export as `bone_0037`..`bone_0042` instead of `Hips`, `Spine2`, `Neck`, `Head`.
* **Exact Implementation Spec (`tools/pd2-las/model_to_glb.py`):**
  1. Replace `TO_GLTF` (lines 78–83) with the true row-vector basis matrix (`p_gltf = p_diesel @ TO_GLTF` mapping `[x, y, z, 1] -> [0.01x, 0.01z, -0.01y, 1]`):
     ```python
     TO_GLTF = np.array([
         [0.01,  0.0,   0.0,  0.0],
         [0.0,   0.0,  -0.01, 0.0],
         [0.0,   0.01,  0.0,  0.0],
         [0.0,   0.0,   0.0,  1.0],
     ], dtype=np.float64)
     FROM_GLTF = np.linalg.inv(TO_GLTF)
     ```
  2. Update vertex & normal transforms (lines 313–318) to drop `.T`:
     - `positions = (np.asarray(geo["verts"], dtype=np.float64) @ TO_GLTF[:3, :3]).astype(np.float32)`
     - `nrm = np.asarray(geo["normals"], dtype=np.float64) @ TO_GLTF[:3, :3]`
     Update the module docstring matrix literal to match.
  3. Build a section-id → `name_hash` map once inside `export_glb()`:
     ```python
     obj_hashes = {
         s.id: dm.decode_object3d(s.payload)["name_hash"]
         for s in unit.model.sections
         if s.type in (dm.OBJECT3D, dm.MODEL_DATA)
     }
     ```
  4. Fix `joint_node(bone_id)` to conjugate both matrices into unit-scale glTF meters and resolve names via `obj_hashes`:
     ```python
     def joint_node(bone_id: int) -> int:
         if bone_id in joints:
             return joints[bone_id][0]
         inv_bind = bone_ibm[bone_id]
         world = FROM_GLTF @ np.linalg.inv(inv_bind) @ TO_GLTF
         ibm_gltf = FROM_GLTF @ inv_bind @ TO_GLTF
         name_hash = obj_hashes.get(bone_id)
         name = unit.names.get(name_hash, f"bone_{bone_id:04d}") if name_hash is not None else f"bone_{bone_id:04d}"
         nodes.append({"name": name, "matrix": [float(v) for v in world.flatten()]})
         joints[bone_id] = (len(nodes) - 1, ibm_gltf)
         return joints[bone_id][0]
     ```
     *(Using `obj_hashes.get(bone_id)` keeps synthetic models without `OBJECT3D` sections working.)*
* **Tests to Add:**
  1. In `tests/test_model_to_glb.py`:
     - Add `OBJECT3D` sections for ids 7 (`boneA`) and 9 (`boneB`) in `build_model()`, and assert the exported joint nodes are named `"boneA"` and `"boneB"` (not `bone_0007`).
     - Assert each joint node's translation (`world[3, :3]`) matches `(0.0, 1.50, 0.0)` and `(0.0, 1.60, 0.0)` m (NOT `-1.50` / `-1.60`) and `world[:3, :3]` is orthonormal (`det ≈ +1`, scale `1.0`).
     - Assert posed skinning: rotating joint 0 by 90° around Y (`W_posed = R_y @ world`) keeps a vertex at `(0.0, 1.50, 0.0)` stationary (`‖v @ ibm[0] @ W_posed - v‖ < 1e-5`).
  2. In `tests/test_miranda_glb_pack.py`:
     - Assert the 4 joint names include `"Head"`, `"Neck"`, `"Spine2"` (no `"bone_"` fallback names).
     - Assert the `"Head"` joint node translation has `y > 1.5` m (head height, not underground).
* **Rebuild & Verify:**
  ```sh
  make -sC tools/pd2-las glb
  make -sC tools/pd2-las fresh
  make -sC tools/pd2-las green
  ```
  Confirm `git status --short dist/` shows **only** `dist/Miranda/Miranda_Custom_over_Hila_GLB.zip` and its `.sha256`.

---

### T14 — Fix `beardlib_sound_fix.lua` recursive hook stacking on repeated `Sound:Open()`; rebuild `Geralt_VO_over_Rust.zip`
* **Priority:** P1 | **Byte impact:** `REBUILDS-PACK` (`dist/Geralt/Geralt_VO_over_Rust.zip` only; not yet verified in game)
* **Files:** `tools/build_geralt_vo_mod.py`, `tests/test_geralt_vo_pack.py`, `dist/Geralt/Geralt_VO_over_Rust.zip{,.sha256}`, `docs/pd2-las/DECISIONS.md`, `tools/pd2-las/MODLOG.md`
* **Problem:** Vanilla BeardLib 5.2.0's `SoundManager:Open()` (`SoundManager.lua:342-358`) wraps `SoundDevice.create_source` and `Unit.sound_source` **without** an idempotency guard. Because `beardlib_sound_fix.lua` fixes `self.Closed = false` and calls `orig_open(self)` on every `Setup:init_finalize()`, repeated `Close() -> Open()` transitions in one session stack N nested closures onto `Unit.sound_source` and `SoundDevice.create_source`, firing `create_source_hooks` and `set_link_object` N times per call.
* **Exact Implementation Spec (`tools/build_geralt_vo_mod.py:render_sound_fix_lua`):**
  1. In `sm:Open()` inside `render_sound_fix_lua()`, replace `return orig_open(self)` with an idempotency guard:
     ```lua
     if not self._um_open_hooked and XAudio and SoundSource and Unit then
         self._um_open_hooked = true
         return orig_open(self)
     end
     ```
     (Buffers, `sound_ids`, `StoreFloat`, and `self.Closed = false` still restore on every `Open()` call; only the engine metatable wrapping runs once per Lua state.)
* **Tests to Add (`tests/test_geralt_vo_pack.py`):**
  - Add `SoundDevice.create_source` to `LUA_BEARDLIB_HOST`, register a counter via `BeardLib.Managers.Sound:CreateSourceHook("count_test", ...)`, run 3 `init_finalize()` / `unload_packages()` cycles, call `SoundDevice:create_source("probe")`, and assert the hook fires **exactly once** (not 3 times).
* **Rebuild & Verify:**
  ```sh
  make -sC tools/pd2-las voices_geralt
  .venv/bin/python -m pytest tests/test_geralt_vo_pack.py
  make -sC tools/pd2-las fresh
  make -sC tools/pd2-las green
  ```
  *(Note: run with `lupa` installed via `bash tools/pd2-las/recover_env.sh --extras` so the LuaJIT tests execute rather than skip.)*

---

## Summary Checklist for Tracking Progress

| Wave | Tasks | Expected `dist/` Diff | Required Checks |
| --- | --- | --- | --- |
| **Wave 1** | T1–T8 | **None** (0 files) | `make -sC tools/pd2-las green` + `fresh` |
| **Wave 2** | T9–T12 | **None** (0 files; 2 PNGs in `docs/renders/` for T11) | `make -sC tools/pd2-las green` + `fresh` |
| **Wave 3** | T13–T14 | `Miranda_Custom_over_Hila_GLB.zip{,.sha256}` + `Geralt_VO_over_Rust.zip{,.sha256}` | `recover_env.sh --extras` + `green` + `fresh` + `D121` in `DECISIONS.md` |
