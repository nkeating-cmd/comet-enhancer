/* Comet Enhancer — UI logic (v0.2.0). Talks to Python via pywebview.api. */
"use strict";

const $ = (id) => document.getElementById(id);
const els = {
  version: $("app-version"), dotFfmpeg: $("dot-ffmpeg"), dotGpu: $("dot-gpu"),
  gpuName: $("gpu-name"), dotHdr: $("dot-hdr"), openLog: $("open-log"),
  diagBtn: $("copy-diag"),
  statusBar: $("status-bar"), statusText: $("status-text"), statusDismiss: $("status-dismiss"),
  dropZone: $("drop-zone"), dropEmpty: $("drop-empty"), browseBtn: $("browse-btn"),
  fileCard: $("file-card"), fileName: $("file-name"), fileMeta: $("file-meta"), changeFile: $("change-file"),
  recentRow: $("recent-row"), recentList: $("recent-list"),
  previewCard: $("preview-card"), previewStart: $("preview-start"), previewStartLabel: $("preview-start-label"),
  previewBtn: $("preview-btn"), compareBtn: $("compare-btn"), renderBtn: $("render-btn"), cancelBtn: $("cancel-btn"),
  outputName: $("output-name"),
  progressCard: $("progress-card"), progressPhase: $("progress-phase"), progressPct: $("progress-pct"),
  progressElapsed: $("progress-elapsed"), progressFill: $("progress-fill"), progressDetail: $("progress-detail"),
  doneRow: $("done-row"), openResult: $("open-result"), showFolder: $("show-folder"),
  presetHome: $("preset-home"), presetFilm: $("preset-film"), presetMinidv: $("preset-minidv"), presetVhs: $("preset-vhs"),
  profileName: $("profile-name"), profileSave: $("profile-save"), profileChips: $("profile-chips"),
  profileExport: $("profile-export"), profileImport: $("profile-import"),
  container: $("opt-container"), codec: $("opt-codec"), crf: $("opt-crf"), crfLabel: $("crf-label"),
  preset: $("opt-preset"), gpu: $("opt-gpu"), tenbit: $("opt-tenbit"),
  deinterlace: $("opt-deinterlace"),
  deblock: $("opt-deblock"), deband: $("opt-deband"), denoise: $("opt-denoise"),
  sharpen: $("opt-sharpen"), height: $("opt-height"),
  grain: $("opt-grain"), stabilise: $("opt-stabilise"),
  hdr: $("opt-hdr"), hdrBadge: $("hdr-badge"), hdrHint: $("hdr-hint"), hdrCheckBtn: $("hdr-check-btn"),
  outdir: $("opt-outdir"), pickOutdir: $("pick-outdir"), autoopen: $("opt-autoopen"),
  aiBadge: $("ai-badge"), aiInstaller: $("ai-installer"), aiControls: $("ai-controls"),
  aiInstallBtn: $("ai-install-btn"), aiUpscale: $("opt-ai-upscale"), aiDpir: $("opt-ai-dpir"),
  aiRife: $("opt-ai-rife"),
  aiUpDesc: $("ai-up-desc"), aiDpirDesc: $("ai-dpir-desc"), aiRifeDesc: $("ai-rife-desc"),
  aiFolderBtn: $("ai-folder-btn"),
  rangeStart: $("range-start"), rangeEnd: $("range-end"), rangeBtn: $("range-btn"),
  deflicker: $("opt-deflicker"), autocolour: $("opt-autocolour"), audioclean: $("opt-audioclean"),
  audioloudnorm: $("opt-audioloudnorm"), audiodeess: $("opt-audiodeess"),
  restoreBadge: $("restore-badge"), restoreInstaller: $("restore-installer"),
  restoreControls: $("restore-controls"), restoreInstallBtn: $("restore-install-btn"),
  removedust: $("opt-removedust"), removescratches: $("opt-removescratches"),
  mcdenoise: $("opt-mcdenoise"), derainbow: $("opt-derainbow"), filmweave: $("opt-filmweave"),
  /* ---- images mode ---- */
  modeVideo: $("mode-video"), modeImages: $("mode-images"),
  videoLeft: $("video-left"), imagesLeft: $("images-left"),
  videoRight: $("video-right"), imagesRight: $("images-right"),
  imgDropZone: $("img-drop-zone"), imgDropEmpty: $("img-drop-empty"), imgBrowseBtn: $("img-browse-btn"),
  imgBrowseFolderBtn: $("img-browse-folder-btn"),
  imgFileCard: $("img-file-card"), imgFileName: $("img-file-name"), imgFileMeta: $("img-file-meta"),
  imgPreviewWrap: $("img-preview-wrap"), imgPreview: $("img-preview"), imgPreviewNote: $("img-preview-note"),
  imgMpHint: $("img-mp-hint"), imgChangeFile: $("img-change-file"),
  imgFolderCard: $("img-folder-card"), imgFolderName: $("img-folder-name"),
  imgFolderMeta: $("img-folder-meta"), imgChangeFolder: $("img-change-folder"),
  imgBatchCard: $("img-batch-card"), imgBatchList: $("img-batch-list"),
  imgBatchProjection: $("img-batch-projection"), imgBatchOutdir: $("img-batch-outdir"),
  imgBatchBtn: $("img-batch-btn"), imgBatchCancel: $("img-batch-cancel"),
  imgBatchProgress: $("img-batch-progress"), imgBatchPhase: $("img-batch-phase"),
  imgBatchTiming: $("img-batch-timing"), imgBatchFill: $("img-batch-fill"),
  imgBatchSummary: $("img-batch-summary"),
  imgActionCard: $("img-action-card"), imgPlan: $("img-plan"), imgEnhanceBtn: $("img-enhance-btn"),
  imgCancelBtn: $("img-cancel-btn"), imgOutputName: $("img-output-name"),
  imgResultCard: $("img-result-card"), imgZoomFit: $("img-zoom-fit"), imgZoom100: $("img-zoom-100"),
  imgCompareNote: $("img-compare-note"), imgCompare: $("img-compare"),
  imgAfter: $("img-after"), imgBefore: $("img-before"), imgBeforeClip: $("img-before-clip"),
  imgHandle: $("img-handle"), imgWipe: $("img-wipe"),
  imgOpenResult: $("img-open-result"), imgShowFolder: $("img-show-folder"),
  imgAiGate: $("img-ai-gate"), imgAiInstallBtn: $("img-ai-install-btn"),
  imgEngineGate: $("img-engine-gate"), imgAiBadge: $("img-ai-badge"),
  imgModel: $("opt-img-model"), imgModelDesc: $("img-model-desc"),
  imgDpir: $("opt-img-dpir"), imgDpirDesc: $("img-dpir-desc"),
  imgFormat: $("opt-img-format"), imgQualityRow: $("img-quality-row"),
  imgQuality: $("opt-img-quality"), imgQualityLabel: $("img-quality-label"),
  imgOutdir: $("opt-img-outdir"), imgPickOutdir: $("img-pick-outdir"),
  imgMaxMp: $("opt-img-maxmp"), imgMaxMpDesc: $("img-maxmp-desc"),
  imgKeepExif: $("opt-img-keep-exif"), imgKeepAlpha: $("opt-img-keep-alpha"),
  imgTarget: $("opt-img-target"), imgTargetDesc: $("img-target-desc"),
  imgTargetPxRow: $("img-targetpx-row"), imgTargetPx: $("opt-img-targetpx")
};
let aiModelsDir = null;

let file = null;
let running = false;
let lastOutput = null;
let hdrVerified = false;
let hdrAvailable = true;
let profiles = {};
let previewedKeys = new Set();   // file+opts combos that have had a preview
let elapsedTimer = null;
let elapsedT0 = 0;
/* images mode */
let mode = "video";              // "video" | "images"
let imgFile = null;
let imgOutput = null;
let imgZoom = false;             // false = fit, true = 1:1 detail crop
let imagesReady = false;         // engine has core.render_image
/* batch. imgFile (one image) and imgBatch (a folder) are mutually exclusive - loading either
   clears the other, so there is never a question about what "Enhance" would act on. */
let imgBatch = null;             // {dir, name, files:[{path,name,mp,sizeMB,bad?}], probed, probeLimit}
/* The folder we're currently expecting scan events for. Python is the real supersede authority
   (scan_folder bumps a token and an abandoned scan pushes nothing), so this only has to reject
   events from a scan we've since moved off. It matches on DIR, not on a token, deliberately:
   scan_folder's token arrives on a PROMISE, while the scan's events arrive by push - a small
   folder can finish scanning before that promise resolves, so a token compare would drop the very
   'folder-scanned' we're waiting for and the card would never populate. */
let batchScanDir = null;
let batchRunning = false;
let batchArmed = false;          // long-run confirmation: Enhance all needs a second click
let batchSecPerMp = null;        // from env_info - Python owns the measurements
let batchResults = {};           // path -> "done" | "failed", accumulated from 'batch-item' events

/* ---- helpers ---- */
function status(text, kind) {
  els.statusText.textContent = text;
  els.statusBar.className = "status-bar" + (kind ? " " + kind : "");
  els.statusBar.hidden = false;
}
els.statusDismiss.addEventListener("click", () => { els.statusBar.hidden = true; });

function mmss(s) {
  s = Math.max(0, Math.floor(s || 0));
  if (s < 3600) return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0");
  return Math.floor(s / 3600) + ":" + String(Math.floor((s % 3600) / 60)).padStart(2, "0") + ":" + String(s % 60).padStart(2, "0");
}

/* Parse "90", "1:30" or "1:02:03" (or seconds with a decimal) into seconds. NaN if malformed. */
function parseTime(str) {
  str = (str || "").trim();
  if (!str) return NaN;
  if (/^\d+(\.\d+)?$/.test(str)) return parseFloat(str);
  const parts = str.split(":");
  if (parts.some((x) => x.trim() === "" || isNaN(Number(x)))) return NaN;
  return parts.reduce((acc, p) => acc * 60 + Number(p), 0);
}

function collectOpts() {
  return {
    container: els.container.value,
    codec: els.codec.value,
    crf: els.crf.value,
    preset: els.preset.value,
    gpuMode: els.gpu.value,
    tenBit: els.tenbit.checked,
    deinterlace: els.deinterlace.value,
    deblock: els.deblock.checked,
    deband: els.deband.checked,
    denoise: els.denoise.value,
    sharpen: els.sharpen.checked,
    targetHeight: els.height.value,
    grain: els.grain.value,
    stabilise: els.stabilise.checked,
    hdr: els.hdr.checked && hdrVerified,
    aiUpscale: els.aiUpscale ? els.aiUpscale.value : "off",
    aiDpir: els.aiDpir ? els.aiDpir.value : "off",
    aiRife: els.aiRife ? els.aiRife.value : "off",
    deflicker: els.deflicker.checked,
    autoColour: els.autocolour.checked,
    audioClean: els.audioclean.checked,
    audioLoudnorm: els.audioloudnorm.checked,
    audioDeess: els.audiodeess.checked,
    removeDust: els.removedust.checked,
    removeScratches: els.removescratches.checked,
    mcDenoise: els.mcdenoise.value,
    deRainbow: els.derainbow.checked,
    filmWeave: els.filmweave.checked,
    outputDir: els.outdir.value.trim(),
    autoOpenPreview: els.autoopen.checked
  };
}

function optsKey() {
  if (!file) return "";
  const o = collectOpts();
  delete o.outputDir; delete o.autoOpenPreview;
  return file.path + "::" + JSON.stringify(o);
}

/* Images opts are kept OUT of collectOpts(): that object is handed straight to the video engine and
   saved as a profile. These are the engine's image contract, nothing more. */
function collectImgOpts() {
  return {
    imgModel: els.imgModel.value,
    imgDpir: els.imgDpir.value,
    imgFormat: els.imgFormat.value,
    imgQuality: parseInt(els.imgQuality.value, 10),
    outDir: els.imgOutdir.value.trim(),
    // Now user-settable. It was omitted so the engine's 200 default was the single source, but the
    // guard's own error text said "raise the megapixel limit" and there was no way to. 0 = no limit
    // (the engine treats falsy as "skip the guard"). (2026-07-18)
    imgMaxMp: parseInt(els.imgMaxMp.value, 10),
    // Post-model downsample target. Only sets the SAVED size - the model still renders at its
    // own scale, so this changes neither the RAM nor the time. (2026-07-18)
    imgTarget: els.imgTarget.value,
    imgTargetPx: parseInt(els.imgTargetPx.value, 10) || 0,
    // Re-attached AFTER the render - neither can survive the y4m pipe, so neither is a flag on
    // the render itself. Default on: this is what people assume already happens. (2026-08-15)
    imgKeepExif: els.imgKeepExif.checked,
    imgKeepAlpha: els.imgKeepAlpha.checked
  };
}

function saveUi() {
  // Persist both modes' settings in one blob (no localStorage in this shell); profiles stay
  // video-only, so they never call applyImgOpts.
  if (window.pywebview) {
    pywebview.api.save_ui_settings(Object.assign({}, collectOpts(), collectImgOpts(), { mode }));
  }
  updateOutputName();
  updateImgOutputName();
}

function updateOutputName() {
  if (!file) { els.outputName.textContent = ""; return; }
  const o = collectOpts();
  const base = file.name.replace(/\.[^.]+$/, "");
  els.outputName.textContent = "→ " + base + " [enhanced]." + o.container +
    (o.outputDir ? "   in " + o.outputDir : "");
}

function setRunning(on) {
  running = on;
  els.previewBtn.disabled = on || !file;
  els.compareBtn.disabled = on || !file;
  els.renderBtn.disabled = on || !file;
  els.rangeBtn.disabled = on || !file;
  els.hdrCheckBtn.disabled = on || !file || !hdrAvailable || hdrVerified;
  els.cancelBtn.hidden = !on;
  els.imgEnhanceBtn.disabled = on || !imgFile;
  els.imgBrowseBtn.disabled = on;
  els.imgChangeFile.disabled = on;
  els.imgCancelBtn.hidden = !on;
  els.imgBatchBtn.disabled = on || !imgBatch || !imgBatch.files.length;
  els.imgBrowseFolderBtn.disabled = on;
  els.imgChangeFolder.disabled = on;
  els.imgBatchCancel.hidden = !(on && batchRunning);
  if (!on) disarmBatch();
  if (on) {
    els.doneRow.hidden = true;
    els.statusBar.hidden = true;
    elapsedT0 = Date.now();
    els.progressElapsed.textContent = "0:00";
    if (elapsedTimer) clearInterval(elapsedTimer);
    elapsedTimer = setInterval(() => {
      els.progressElapsed.textContent = mmss((Date.now() - elapsedT0) / 1000);
    }, 1000);
  } else if (elapsedTimer) {
    clearInterval(elapsedTimer); elapsedTimer = null;
  }
}

function setFile(info) {
  if (!info || info.error) { status((info && info.error) || "Could not read that file.", "error"); return; }
  file = info;
  els.dropEmpty.hidden = true;
  els.fileCard.hidden = false;
  els.fileName.textContent = info.name;
  els.fileMeta.textContent =
    `${info.width}×${info.height}  ·  ${mmss(info.duration)}  ·  ` +
    `${(info.fps || 0).toFixed(2)} fps  ·  ${info.sizeMB} MB`;
  els.previewCard.hidden = false;
  setRunning(false);
  updatePreviewLabel();
  updateOutputName();
}

function updatePreviewLabel() {
  const pct = parseInt(els.previewStart.value, 10);
  let t = "";
  if (file && file.duration) t = "  (" + mmss(file.duration * pct / 100) + ")";
  els.previewStartLabel.textContent = pct + "%" + t;
}

/* ================= IMAGES MODE ================= */

const IMG_MODEL_DESC = {
  photo: "Default. 4xRealWebPhoto_v4_dat2 (CC-BY-4.0) — a 4× DAT model for damaged photos: JPEG artefacts, blur, noise. Best general pick for scanned prints. Trained on web damage, not scanner damage, so it won't touch dust, scratches or dye fade.",
  scan: "4xNomos2_hq_dat2 (CC-BY-4.0) — 4×, tuned for scans that are already clean and sharp. It assumes a good source and won't fight artefacts; use Photo if the original is noisy or JPEG-damaged.",
  general: "RealESRGAN AnimeVideo 2× — bundled in the AI pack, no download, and by far the fastest option here (~12s vs ~25s+). But it is ANIME-trained: on faces and skin it tends toward plastic. It is the FAST fallback, not the safe one — for photos use Photo or Scan.",
  anime: "Real-CUGAN / RealESRGAN AnimeVideo — trained on anime and illustration. On real photos it tends to smooth skin and detail into plastic. Use it for drawings, not faces.",
  custom: "Advanced — you don't need this. Runs your OWN .onnx from the custom models folder. For scanned photos pick Photo instead.",
  off: "No AI upscaling. The image is only converted to the output format (plus Neural repair, if that's on)."
};
const IMG_DPIR_DESC = {
  off: "",
  deblock: "Neural removal of JPEG/compression blocking. Worth it on anything that's been saved as a JPEG more than once.",
  denoise: "Neural denoise for scanner and sensor grain. Gentler on fine detail than a classic denoise, but heavier.",
  both: "Both neural passes — deblock then denoise. Best for a badly re-compressed source; roughly double the time."
};
/* Photo/Scan are 4x models, so a source over ~12.5 MP already projects past the default guard -
   worth saying BEFORE a long render fails, not after. The limit is now user-settable, so read it
   from the control rather than assuming 200. 0 = no limit.
   A dead 4x-model list was deleted from here in v0.11.2: declared, never read anywhere, and its
   comment implied it drove the guard - exactly the leftover-from-a-rename shape that produced
   the v0.10.0 undeclared-guard ReferenceError. Scale comes from IMG_MODEL_SCALE, full stop.
   Neither dead identifier is named here on purpose: a bare grep for each returning nothing is a
   standing regression gate (see CLAUDE.md), and quoting them in a comment would defeat it. */
const IMG_MODEL_SCALE = { photo: 4, scan: 4, general: 2, anime: 2, custom: 4, off: 1 };
function imgMaxMp() { return parseInt(els.imgMaxMp.value, 10) || 0; }

const IMG_MAXMP_DESC = {
  "0": "No guard. The render will start no matter how big the result is — if it's too big for the machine you'll get an out-of-memory error or a very long wait instead of a refusal.",
  "200": "Default. Refuses anything over 200 MP up front. A 4× model hits this from a ~12.5 MP source.",
  "400": "Allows up to a ~10 MP source at 4× (e.g. 5120×2880 → 236 MP).",
  "800": "Allows a ~20 MP source at 4×. Expect a long render and a very large file.",
  "1600": "Allows a ~40 MP source at 4×. Only if you know the machine can take it."
};

/* ---- target resolution (mirrors enhance_core's _image_target_long_edge/_image_target_dims) ----
   Everything is in DISPLAY dims here, which is what probe_image reports (rotation-corrected) and
   what the user is looking at. The engine converts to BestSource's raw orientation internally.
   Kept in lockstep with the engine deliberately: this is the number the user decides on. */
const IMG_TARGET_DESC = {
  native: "No downsample — save whatever the model produces (4× from a Photo/Scan model). Biggest file, all of the model's detail.",
  "2x": "Run the model at its full scale, then reduce to 2× the source. The restoration standard: a 4× render reduced to 2× beats a native 2× model. Same RAM and time as Native — only the saved file is smaller.",
  "1x": "Back to the source's own size. Useful for repair-only work (denoise/deblock) where you want the cleanup, not the enlargement.",
  "4k": "3840 px on the LONG edge, aspect preserved — so a 4:3 photo is 3840×2880, and a portrait shot is 2880×3840. Not a 3840×2160 box crop.",
  "8k": "7680 px on the LONG edge, aspect preserved. Roughly a 4× of a 4 MP source.",
  custom: "Pick the long edge yourself. The short edge follows the source's aspect ratio."
};
const IMG_TARGET_LONG_EDGE = { "4k": 3840, "8k": 7680 };
const IMG_TARGET_MIN_PX = 16;

function imgTargetLongEdge(target, targetPx, w, h) {
  if (!target || target === "native") return 0;
  if (target === "1x") return Math.max(w, h);
  if (target === "2x") return 2 * Math.max(w, h);
  if (IMG_TARGET_LONG_EDGE[target]) return IMG_TARGET_LONG_EDGE[target];
  if (target === "custom") return (targetPx >= IMG_TARGET_MIN_PX) ? targetPx : 0;
  return 0;
}

/* Final SAVED dims -> {w, h, resized}. Never upscales: a target at or past the model output
   means no resize at all (a kernel adds pixels, not detail). */
function imgFinalDims(w, h, scale, longEdge) {
  const mw = Math.round(w * scale), mh = Math.round(h * scale);
  const modelLong = Math.max(mw, mh);
  if (!longEdge || !modelLong || longEdge >= modelLong) return { w: mw, h: mh, resized: false };
  if (mw >= mh) return { w: longEdge, h: Math.max(1, Math.round(mh * longEdge / mw)), resized: true };
  return { w: Math.max(1, Math.round(mw * longEdge / mh)), h: longEdge, resized: true };
}

/* The saved dims for the currently loaded image + options, or null if nothing is loaded. */
function imgPlannedDims() {
  if (!imgFile || !imgFile.width || !imgFile.height) return null;
  const o = collectImgOpts();
  const scale = IMG_MODEL_SCALE[o.imgModel] || 1;
  const le = imgTargetLongEdge(o.imgTarget, o.imgTargetPx, imgFile.width, imgFile.height);
  const d = imgFinalDims(imgFile.width, imgFile.height, scale, le);
  d.scale = scale;
  d.modelW = Math.round(imgFile.width * scale);
  d.modelH = Math.round(imgFile.height * scale);
  // The user asked for MORE than the model makes - the engine will save at native and warn.
  d.clamped = !!(le && le > Math.max(d.modelW, d.modelH));
  return d;
}

function updateImgDesc() {
  els.imgModelDesc.textContent = IMG_MODEL_DESC[els.imgModel.value] || "";
  els.imgDpirDesc.textContent = IMG_DPIR_DESC[els.imgDpir.value] || "";
  els.imgMaxMpDesc.textContent = IMG_MAXMP_DESC[els.imgMaxMp.value] || "";
  els.imgTargetDesc.textContent = IMG_TARGET_DESC[els.imgTarget.value] || "";
  els.imgTargetPxRow.hidden = els.imgTarget.value !== "custom";
  els.imgQualityRow.hidden = els.imgFormat.value !== "jpg";
  els.imgQualityLabel.textContent = els.imgQuality.value;
  updateImgPlan();
  reflectMp();
}

function updateImgPlan() {
  if (!imgFile) { els.imgPlan.textContent = ""; return; }
  const o = collectImgOpts();
  const bits = [];
  if (o.imgDpir !== "off") bits.push("neural " + (o.imgDpir === "both" ? "deblock + denoise" : o.imgDpir));
  bits.push(o.imgModel === "off" ? "no upscale" : els.imgModel.selectedOptions[0].textContent.split("—")[0].trim() + " upscale");
  bits.push(o.imgFormat.toUpperCase() + (o.imgFormat === "jpg" ? " q" + o.imgQuality : ""));
  const d = imgPlannedDims();
  if (d) bits.push(d.w + "×" + d.h + (d.resized ? " (downsampled from " + d.modelW + "×" + d.modelH + ")" : ""));
  els.imgPlan.textContent = bits.join("  ·  ");
}

const IMG_EXT = { png: "png", jpg: "jpg", tiff: "tiff" };
function updateImgOutputName() {
  if (!imgFile || !els.imgOutputName) { if (els.imgOutputName) els.imgOutputName.textContent = ""; return; }
  const o = collectImgOpts();
  const base = imgFile.name.replace(/\.[^.]+$/, "");
  const d = imgPlannedDims();
  els.imgOutputName.textContent = "→ " + base + " [enhanced]." + (IMG_EXT[o.imgFormat] || o.imgFormat) +
    (d ? "   " + d.w + "×" + d.h : "") +
    (o.outDir ? "   in " + o.outDir : "");
}

/* Tell the user the projected output BEFORE they hit Enhance, against the limit they actually
   chose. The old version hardcoded 200 and said "it will refuse rather than run out of VRAM" -
   which both ignored the (then non-existent) control and asserted a VRAM failure nobody measured.
   Tiling bounds VRAM to tile-sized tensors; the full frame is assembled in SYSTEM RAM. */
function reflectMp() {
  const mp = imgFile ? Number(imgFile.mp || 0) : 0;
  if (!imgFile || mp <= 0) { els.imgMpHint.hidden = true; return; }
  const model = els.imgModel.value;
  const scale = IMG_MODEL_SCALE[model] || 1;
  const limit = imgMaxMp();
  const outMp = mp * scale * scale;
  const outW = Math.round((imgFile.width || 0) * scale);
  const outH = Math.round((imgFile.height || 0) * scale);
  const dims = (outW && outH) ? " (" + outW + "×" + outH + ")" : "";
  // Mirrors the engine's IMAGE_RAM_FACTOR. One RGBS float32 frame is w*h*3*4, but the pipeline
  // holds several at once - a 236 MP render measured 6.4 GB against a 2.83 GB one-frame figure.
  const ramGb = (outMp * 1e6 * 3 * 4 * 2.3) / 1e9;

  // 🔴 outMp/outW/outH above are the MODEL OUTPUT - the intermediate - and they must stay that
  // way. The target resize happens AFTER the model, so it changes neither the RAM nor whether
  // the guard fires. Quoting the target's MP here would tell the user a 236 MP render is an
  // 8 MP one. What the target DOES change is the saved size, so name it separately.
  const d = imgPlannedDims();
  const saved = (d && d.resized) ? " Saved at " + d.w + "×" + d.h + " (~" + Math.round(d.w * d.h / 1e6) +
    " MP) after the downsample — but the " + scale + "× intermediate above is what costs the RAM " +
    "and the time; the target only sets what's written to disk." : "";

  if (limit && outMp > limit) {
    els.imgMpHint.hidden = false;
    els.imgMpHint.className = "hint mp-flag bad";
    els.imgMpHint.textContent = "At " + scale + "× this outputs ~" + Math.round(outMp) + " MP" + dims +
      ", over your " + limit + " MP limit — Enhance will refuse. Raise the Size limit under Output, " +
      "pick a smaller model, or resize the source first." +
      (d && d.resized ? " (A target of " + d.w + "×" + d.h + " does NOT get you past this — the model " +
        "still renders " + Math.round(outMp) + " MP before the downsample.)" : "");
    return;
  }
  if (outMp > 200) {
    els.imgMpHint.hidden = false;
    els.imgMpHint.className = "hint mp-flag";
    els.imgMpHint.textContent = "At " + scale + "× this outputs ~" + Math.round(outMp) + " MP" + dims +
      " — allowed by your " + (limit ? limit + " MP limit" : "'no limit' setting") +
      ", but expect ~" + ramGb.toFixed(1) + " GB of RAM for the frame and a long render." +
      (saved || " Expect a very large file.");
    return;
  }
  if (d && d.clamped) {
    els.imgMpHint.hidden = false;
    els.imgMpHint.className = "hint mp-flag";
    els.imgMpHint.textContent = "Your target is bigger than the " + model + " model's output (" +
      outW + "×" + outH + "), so it will be saved at that native size. A resize can't add detail " +
      "the model didn't reconstruct.";
    return;
  }
  if (d && d.resized) {
    els.imgMpHint.hidden = false;
    els.imgMpHint.className = "hint";
    els.imgMpHint.textContent = "Renders " + outW + "×" + outH + " (~" + Math.round(outMp) +
      " MP, ~" + ramGb.toFixed(1) + " GB RAM), then downsamples to " + d.w + "×" + d.h +
      ". The intermediate is what costs the RAM and the time; the target only sets what's saved.";
    return;
  }
  els.imgMpHint.hidden = true;
}

function setImgFile(info) {
  if (!info || info.error) { status((info && info.error) || "Could not read that image.", "error"); return; }
  imgFile = info;
  imgOutput = null;
  clearBatch();                  // one image and one folder can't both be loaded
  els.imgDropEmpty.hidden = true;
  els.imgFileCard.hidden = false;
  els.imgResultCard.hidden = true;
  els.imgActionCard.hidden = false;
  els.imgFileName.textContent = info.name;
  const mp = Number(info.mp || 0);
  els.imgFileMeta.textContent =
    `${info.width}×${info.height}  ·  ${mp.toFixed(mp < 10 ? 2 : 1)} MP  ·  ${info.sizeMB} MB`;
  requestImgPreview(info);
  setRunning(false);
  updateImgDesc();
  updateImgOutputName();
}

/* Ask Python for a downscaled preview of the SOURCE. Fire-and-forget: the bytes come back as an
   'image-preview' event, because a 34 MP TIFF takes real time to decode and a js_api call must not
   sit on the bridge while it does. */
function requestImgPreview(info) {
  els.imgPreviewWrap.hidden = true;
  els.imgPreview.removeAttribute("src");
  els.imgPreviewNote.textContent = "Rendering preview…";
  if (window.pywebview) pywebview.api.image_preview(info.path);
}

async function browseImage() {
  const info = await pywebview.api.pick_image();
  if (info) setImgFile(info);
}

/* ---- batch ---- */
function clearBatch() {
  imgBatch = null;
  batchResults = {};
  batchScanDir = null;           // any scan already in flight is now stale
  disarmBatch();
  els.imgFolderCard.hidden = true;
  els.imgBatchCard.hidden = true;
  els.imgBatchSummary.hidden = true;
  els.imgBatchProgress.hidden = true;
}

function disarmBatch() {
  batchArmed = false;
  if (els.imgBatchBtn && !batchRunning) updateBatchBtnLabel();
}

function clearSingleImage() {
  imgFile = null;
  imgOutput = null;
  els.imgFileCard.hidden = true;
  els.imgActionCard.hidden = true;
  els.imgResultCard.hidden = true;
  els.imgPreviewWrap.hidden = true;
  els.imgPreview.removeAttribute("src");
  els.imgPreviewNote.textContent = "";
  els.imgMpHint.hidden = true;
}

async function browseFolder() {
  const d = await pywebview.api.pick_folder();
  if (d) startScan(d);
}

function startScan(dir) {
  clearSingleImage();
  clearBatch();                            // clears batchScanDir - so set it AFTER, not before
  batchScanDir = dir;
  setMode("images");
  els.imgDropEmpty.hidden = true;
  els.imgFolderCard.hidden = false;
  els.imgFolderName.textContent = dir.split(/[\\/]/).filter(Boolean).pop() || dir;
  els.imgFolderMeta.textContent = "Scanning…";
  els.imgFolderCard.title = dir;
  // Through bridge() like every other call. This one was missed in v0.11.2: it has no
  // setRunning to strand, but a rejected promise left the card reading "Scanning…" forever,
  // because imgFolderMeta is only otherwise updated by the folder-scan push events - which
  // never arrive if the call never reached Python.
  bridge(pywebview.api.scan_folder(dir),
         () => { clearBatch(); els.imgDropEmpty.hidden = false; });
}

function renderBatchList(activeIndex, results) {
  if (!imgBatch) return;
  // v0.11.1 FIX: this block used to read an undeclared module-level guard constant. Under
  // "use strict" that threw a ReferenceError here on the DEFAULT model, so the batch list
  // rendered nothing at all. The limit is user-settable (imgMaxMp(), 0 = no guard) and the
  // growth factor is scale^2, not a hardcoded 16 - see the comment above IMG_MODEL_SCALE.
  // The old identifier is deliberately absent from this file so a bare grep stays a clean gate.
  const imgScale = IMG_MODEL_SCALE[els.imgModel.value] || 1;
  const imgGrowth = imgScale * imgScale;
  const imgLimit = imgMaxMp();
  const overGuard = (f) => imgLimit > 0 && imgScale > 1 && !!f.mp && f.mp * imgGrowth > imgLimit;
  els.imgBatchList.innerHTML = "";
  const MAX_ROWS = 200;          // the list is a sanity check, not a file manager
  imgBatch.files.slice(0, MAX_ROWS).forEach((f, i) => {
    const row = document.createElement("div");
    row.className = "batch-row";
    // Pre-flight the two things the engine will refuse or fail on, so they're visible now rather
    // than 40 minutes in. Both still get ATTEMPTED - this is a heads-up, not an exclusion.
    if (f.bad) row.className += " bad";
    else if (overGuard(f)) row.className += " flag";
    if (results && results[f.path]) row.className += " " + results[f.path];
    else if (i === activeIndex) row.className += " doing";
    const n = document.createElement("span");
    n.className = "n"; n.textContent = String(i + 1);
    const nm = document.createElement("span");
    nm.className = "nm"; nm.textContent = f.name;
    nm.title = f.bad ? "Unreadable: " + f.bad
      : overGuard(f)
        ? "At " + imgScale + "× this is ~" + Math.round(f.mp * imgGrowth) + " MP — over the ~" +
          imgLimit + " MP guard, so it will be skipped with a message."
        : f.path;
    const sz = document.createElement("span");
    sz.className = "sz";
    sz.textContent = f.mp ? f.mp.toFixed(f.mp < 10 ? 2 : 1) + " MP" : f.sizeMB + " MB";
    row.appendChild(n); row.appendChild(nm); row.appendChild(sz);
    els.imgBatchList.appendChild(row);
  });
  if (imgBatch.files.length > MAX_ROWS) {
    const more = document.createElement("div");
    more.className = "batch-more";
    more.textContent = "…and " + (imgBatch.files.length - MAX_ROWS) + " more (all of them will run).";
    els.imgBatchList.appendChild(more);
  }
}

/* Rough time projection. Deliberately rough: it is LINEAR in input megapixels from a measured
   640×480 benchmark (Python owns the numbers - see BATCH_SEC_PER_MP), and no one has ever run a
   10 MP photo through this to completion. Better a stated order-of-magnitude than a surprise. */
function batchProjection() {
  if (!imgBatch || !imgBatch.files.length || !batchSecPerMp) return null;
  const model = els.imgModel.value;
  const rate = batchSecPerMp[model];
  if (rate === undefined) return null;
  const measured = imgBatch.files.filter((f) => f.mp > 0);
  if (!measured.length) return null;
  const meanMp = measured.reduce((a, f) => a + f.mp, 0) / measured.length;
  return {
    secs: imgBatch.files.length * meanMp * rate,
    meanMp,
    sampled: measured.length < imgBatch.files.length ? measured.length : 0
  };
}

function humanDur(secs) {
  if (secs < 90) return Math.round(secs) + " s";
  if (secs < 5400) return "~" + Math.round(secs / 60) + " min";
  const h = Math.floor(secs / 3600), m = Math.round((secs % 3600) / 60);
  return "~" + h + " h" + (m ? " " + m + " m" : "");
}

function updateBatchBtnLabel() {
  if (!els.imgBatchBtn) return;
  const n = imgBatch ? imgBatch.files.length : 0;
  if (batchArmed) {
    const p = batchProjection();
    els.imgBatchBtn.textContent = "Yes — start " + n + " image" + (n === 1 ? "" : "s") +
      (p ? " (" + humanDur(p.secs) + ")" : "");
    els.imgBatchBtn.className = "danger";
  } else {
    els.imgBatchBtn.textContent = "Enhance all" + (n ? " " + n : "");
    els.imgBatchBtn.className = "primary";
  }
}

const BATCH_LONG_RUN_SECS = 1800;   // 30 min — past this, ask twice

function updateBatchUi() {
  if (!imgBatch) return;
  els.imgBatchCard.hidden = false;
  const n = imgBatch.files.length;
  els.imgFolderMeta.textContent = n + " image" + (n === 1 ? "" : "s") + " · " +
    (imgBatch.dir || "");
  const p = batchProjection();
  const bits = [];
  if (p) {
    const modelLabel = els.imgModel.selectedOptions[0].textContent.split("—")[0].trim();
    bits.push(n + " × avg " + p.meanMp.toFixed(p.meanMp < 10 ? 2 : 1) + " MP on " + modelLabel +
      " ≈ " + humanDur(p.secs) + ".");
    bits.push("Rough — extrapolated linearly from a measured 640×480 benchmark on this GPU; " +
      "an image this size has never actually been timed here.");
    if (p.sampled) bits.push("Average taken from the first " + p.sampled + " of " + n + " files.");
    if (els.imgDpir.value !== "off") bits.push("Neural repair is ON — it adds time this figure does not include.");
  } else {
    bits.push("No time projection available for this model/selection.");
  }
  const badCount = imgBatch.files.filter((f) => f.bad).length;
  if (badCount) bits.push(badCount + " file" + (badCount === 1 ? "" : "s") +
    " couldn't be read and will be skipped (the run continues).");
  els.imgBatchProjection.textContent = bits.join(" ");
  els.imgBatchProjection.className = "hint" + (p && p.secs > BATCH_LONG_RUN_SECS ? " mp-flag" : "");
  renderBatchList(-1, batchResults);
  updateBatchBtnLabel();
  pywebview.api.batch_out_dir(imgBatch.dir, els.imgOutdir.value.trim())
    .then((d) => { els.imgBatchOutdir.textContent = "→ " + d + "   (originals are never overwritten)"; });
}

function startBatch() {
  if (!imgBatch || running) return;
  const p = batchProjection();
  // Two-step arm rather than a modal confirm(): non-blocking, matches the app's other nudges, and
  // 200 photos × ~24 s is 80 minutes — that deserves a deliberate second click, not a reflex.
  if (p && p.secs > BATCH_LONG_RUN_SECS && !batchArmed) {
    batchArmed = true;
    updateBatchBtnLabel();
    status("That's about " + humanDur(p.secs) + " of GPU time for " + imgBatch.files.length +
      " images. Click again to start, or change the model first.", "warn");
    return;
  }
  batchArmed = false;
  batchRunning = true;
  batchResults = {};             // a re-run starts with a clean set of ticks
  setRunning(true);
  els.imgBatchSummary.hidden = true;
  els.imgBatchProgress.hidden = false;
  els.imgBatchFill.classList.remove("indeterminate");
  els.imgBatchFill.style.width = "2%";
  els.imgBatchPhase.textContent = "Starting…";
  els.imgBatchTiming.textContent = "";
  els.progressCard.hidden = false;
  els.progressFill.classList.add("indeterminate");
  els.progressPhase.textContent = "Batch";
  els.progressDetail.textContent = "";
  updateBatchBtnLabel();
  const opts = collectImgOpts();
  bridge(pywebview.api.start_batch({
    dir: imgBatch.dir, paths: imgBatch.files.map((f) => f.path), opts
  }), () => { batchRunning = false; setRunning(false); });
}

function renderBatchSummary(e) {
  const parts = [];
  const head = e.cancelled ? "Batch cancelled" : "Batch complete";
  parts.push("<h4>" + head + " — " + e.ok.length + " of " + e.total + " succeeded" +
    (e.failed.length ? ", " + e.failed.length + " failed" : "") +
    (e.cancelled ? ", " + Math.max(0, e.total - e.ok.length - e.failed.length) + " not attempted" : "") +
    "</h4>");
  parts.push("<div>Took " + mmss(e.elapsed) + ". Output folder: <span class=\"mono\">" +
    escapeHtml(e.outDir) + "</span></div>");
  if (e.failed.length) {
    parts.push("<div class=\"err\" style=\"margin-top:6px\">Skipped:</div><ul>");
    e.failed.forEach((f) => {
      parts.push("<li><strong>" + escapeHtml(f.name) + "</strong> — " +
        escapeHtml(String(f.error).split("\n")[0].slice(0, 240)) + "</li>");
    });
    parts.push("</ul>");
  }
  els.imgBatchSummary.innerHTML = parts.join("");
  els.imgBatchSummary.hidden = false;
  const btn = document.createElement("button");
  btn.className = "link-btn"; btn.type = "button";
  btn.textContent = "Open output folder";
  btn.addEventListener("click", () => pywebview.api.open_file(e.outDir));
  els.imgBatchSummary.appendChild(btn);
}

function escapeHtml(s) {
  const d = document.createElement("div");
  d.textContent = String(s == null ? "" : s);
  return d.innerHTML;
}

/* ---- before/after wipe ----
   The comparison images come back from Python as data: URIs. They have to: the UI is served over
   pywebview's local HTTP server, so an <img src="file://C:\..."> is blocked outright. */
function applyWipe() {
  const v = parseInt(els.imgWipe.value, 10);
  els.imgBeforeClip.style.width = v + "%";
  els.imgHandle.style.left = v + "%";
}

async function buildCompare() {
  if (!imgFile || !imgOutput) return;
  els.imgResultCard.hidden = false;          // unhide FIRST - clientWidth is 0 while hidden
  const wrap = els.imgCompare;
  const boxW = Math.max(160, Math.min(1600, Math.round(wrap.clientWidth || 480)));
  const boxH = Math.max(120, Math.round(boxW * 0.72));
  els.imgCompareNote.textContent = "Building comparison…";
  let r;
  try {
    r = await pywebview.api.image_compare(imgFile.path, imgOutput, imgZoom ? "zoom" : "fit", boxW, boxH);
  } catch (err) {
    r = { error: String(err) };
  }
  if (!r || r.error) {
    els.imgCompareNote.textContent = (r && r.error) || "Couldn't build the comparison.";
    return;
  }
  els.imgBefore.src = r.before;
  els.imgAfter.src = r.after;
  els.imgCompareNote.textContent = r.note || "";
  applyWipe();
}

function setImgZoom(z) {
  imgZoom = z;
  els.imgZoomFit.classList.toggle("active", !z);
  els.imgZoom100.classList.toggle("active", z);
  // The "active" class is the ONLY thing that conveyed which view is selected, and a CSS class
  // is invisible to a screen reader - so both buttons announced identically. setMode() already
  // does this correctly with aria-selected; this is the same idea for a pressed-toggle pair.
  els.imgZoomFit.setAttribute("aria-pressed", String(!z));
  els.imgZoom100.setAttribute("aria-pressed", String(z));
  buildCompare();
}

/* ---- mode toggle ---- */
/* Arrow-key navigation for the Video|Images tablist, per the ARIA tab pattern. Left/Right (and
   Home/End) move between tabs and activate; the moved-to tab takes focus so the roving tabindex
   set in setMode() stays coherent. */
function bindTablistKeys() {
  const tabs = [els.modeVideo, els.modeImages];
  tabs.forEach((t, i) => t.addEventListener("keydown", (e) => {
    let j = null;
    if (e.key === "ArrowRight" || e.key === "ArrowDown") j = (i + 1) % tabs.length;
    else if (e.key === "ArrowLeft" || e.key === "ArrowUp") j = (i - 1 + tabs.length) % tabs.length;
    else if (e.key === "Home") j = 0;
    else if (e.key === "End") j = tabs.length - 1;
    if (j === null) return;
    e.preventDefault();
    setMode(j === 0 ? "video" : "images");
    tabs[j].focus();
  }));
}

function setMode(m) {
  if (running && m !== mode) { status("Finish or cancel the current job before switching mode.", "warn"); return; }
  mode = m;
  const isImg = m === "images";
  els.modeVideo.classList.toggle("active", !isImg);
  els.modeImages.classList.toggle("active", isImg);
  els.modeVideo.setAttribute("aria-selected", String(!isImg));
  els.modeImages.setAttribute("aria-selected", String(isImg));
  // Roving tabindex. role="tab" promises arrow-key navigation and a single tab stop for the
  // whole tablist; without it a screen-reader user lands here, presses the arrow keys the role
  // told them to press, and nothing happens. Keydown handling is wired below.
  els.modeVideo.tabIndex = isImg ? -1 : 0;
  els.modeImages.tabIndex = isImg ? 0 : -1;
  els.videoLeft.hidden = isImg;
  els.imagesLeft.hidden = !isImg;
  els.videoRight.hidden = isImg;
  els.imagesRight.hidden = !isImg;
  els.progressCard.hidden = true;
  els.statusBar.hidden = true;
  saveUi();
}
bindTablistKeys();
els.modeVideo.addEventListener("click", () => setMode("video"));
els.modeImages.addEventListener("click", () => setMode("images"));

/* ---- images wiring ---- */
els.imgBrowseBtn.addEventListener("click", browseImage);
els.imgChangeFile.addEventListener("click", browseImage);
els.imgBrowseFolderBtn.addEventListener("click", browseFolder);
els.imgChangeFolder.addEventListener("click", browseFolder);
els.imgBatchBtn.addEventListener("click", startBatch);
els.imgBatchCancel.addEventListener("click", () => pywebview.api.cancel());
els.imgWipe.addEventListener("input", applyWipe);
els.imgZoomFit.addEventListener("click", () => setImgZoom(false));
els.imgZoom100.addEventListener("click", () => setImgZoom(true));
els.imgCancelBtn.addEventListener("click", () => pywebview.api.cancel());
els.imgOpenResult.addEventListener("click", () => imgOutput && pywebview.api.open_file(imgOutput));
els.imgShowFolder.addEventListener("click", () => imgOutput && pywebview.api.open_path(imgOutput));
els.imgQuality.addEventListener("input", () => { els.imgQualityLabel.textContent = els.imgQuality.value; });
// A number input only fires 'change' on blur/Enter, so the planned dims would lag a keystroke
// behind. Update the read-outs live; the 'change' handler above still does the saving.
els.imgTargetPx.addEventListener("input", () => { updateImgDesc(); updateImgOutputName(); });
els.imgPickOutdir.addEventListener("click", async () => {
  const d = await pywebview.api.pick_folder();
  if (d) { els.imgOutdir.value = d; saveUi(); }
});
[els.imgModel, els.imgDpir, els.imgFormat, els.imgQuality, els.imgOutdir, els.imgMaxMp,
 els.imgTarget, els.imgTargetPx]
  .forEach((el) => el.addEventListener("change", () => {
    updateImgDesc(); saveUi();
    // The projection, the MP flags and the output path all depend on these - a batch card left
    // showing a Photo-model estimate after switching to Fast 2x would be quietly wrong.
    if (imgBatch && !batchRunning) updateBatchUi();
  }));
els.imgAiInstallBtn.addEventListener("click", () => {
  setRunning(true);
  els.progressCard.hidden = false;
  bridge(pywebview.api.install_ai());
});
els.imgEnhanceBtn.addEventListener("click", () => {
  if (!imgFile || running) return;
  setRunning(true);
  els.progressCard.hidden = false;
  els.progressFill.classList.add("indeterminate");
  els.progressDetail.textContent = "";
  els.progressPhase.textContent = "Starting…";
  els.imgResultCard.hidden = true;
  bridge(pywebview.api.start_image({ path: imgFile.path, opts: collectImgOpts() }));
});

function applyImgOpts(o) {
  if (o.imgModel) els.imgModel.value = o.imgModel;
  if (o.imgDpir) els.imgDpir.value = o.imgDpir;
  if (o.imgFormat) els.imgFormat.value = o.imgFormat;
  if (o.imgQuality) { els.imgQuality.value = o.imgQuality; els.imgQualityLabel.textContent = o.imgQuality; }
  if (o.outDir !== undefined) els.imgOutdir.value = o.outDir || "";
  // Default ON when the key is absent, so a settings blob written before v0.11.2 does not read
  // back as "the user turned metadata off".
  els.imgKeepExif.checked = o.imgKeepExif !== false;
  els.imgKeepAlpha.checked = o.imgKeepAlpha !== false;
  // 0 is a real value here ("no limit"), so test for undefined - not truthiness.
  if (o.imgMaxMp !== undefined && o.imgMaxMp !== null) {
    const v = String(o.imgMaxMp);
    if (Array.prototype.some.call(els.imgMaxMp.options, function (op) { return op.value === v; })) {
      els.imgMaxMp.value = v;
    }
  }
  // Same option-exists check as imgMaxMp: a settings blob written by a newer build (or a hand-
  // edited one) must not leave the select on a value it has no option for, which reads back as
  // "" and would reach the engine as an unknown target.
  if (o.imgTarget) {
    if (Array.prototype.some.call(els.imgTarget.options, function (op) { return op.value === o.imgTarget; })) {
      els.imgTarget.value = o.imgTarget;
    }
  }
  if (o.imgTargetPx) els.imgTargetPx.value = o.imgTargetPx;
}

/* ---- bridge safety ----------------------------------------------------------------
   Every call that first sets a busy state MUST recover from a REJECTED promise, not only
   from a resolved {error}. Six sites used `.then(r => { if (r && r.error) ... })` with no
   `.catch()`. A resolved-with-error was handled; an actual rejection - the bridge still
   initialising, a WebView2 hiccup, Python raising before it can build a reply - was not.
   setRunning(false) never ran, so every primary button stayed disabled and the progress
   card sat on "Starting…" forever, with the Cancel button (same unguarded pattern) unable
   to help. The only way out was restarting the app. One helper, applied everywhere. */
function bridge(promise, onFail) {
  return Promise.resolve(promise)
    .then((r) => {
      if (r && r.error) { (onFail || setRunningOff)(); status(r.error, "error"); return null; }
      return r;
    })
    .catch((err) => {
      (onFail || setRunningOff)();
      const msg = (err && err.message) ? err.message : String(err);
      status("The app's backend didn't respond (" + msg + "). Check the log; restart if it persists.",
             "error");
      return null;
    });
}
function setRunningOff() { setRunning(false); }

/* A <span> with a click listener is invisible to the keyboard: not in the tab order, and it
   ignores Enter/Space. Both the recent-file chips and the profile chips were built that way,
   so neither could be used without a mouse (WCAG 2.1.1 Keyboard, Level A).
   role+tabindex+keydown rather than a real <button> on purpose: the profile chip CONTAINS a
   delete <button>, and a button inside a button is invalid HTML, so promoting the wrapper
   would trade one defect for another. This also leaves every existing CSS rule untouched. */
function makeChip(className, text) {
  const c = document.createElement("span");
  c.className = className;
  c.textContent = text;
  c.setAttribute("role", "button");
  c.tabIndex = 0;
  c.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " " || e.key === "Spacebar") {
      e.preventDefault();
      c.click();
    }
  });
  return c;
}

/* ---- recents ---- */
function renderRecents(list) {
  els.recentList.innerHTML = "";
  const items = (list || []).filter((p) => !file || p !== file.path);
  els.recentRow.hidden = items.length === 0;
  items.forEach((p) => {
    const c = makeChip("recent-chip", p.split(/[\\/]/).pop());
    c.title = p;
    c.addEventListener("click", async () => {
      const info = await bridge(pywebview.api.probe(p), () => {});
      if (info) setFile(info);
    });
    els.recentList.appendChild(c);
  });
}

/* ---- presets + profiles ---- */
function clearPresetActive() {
  document.querySelectorAll(".preset-card.active, .profile-chip.active")
    .forEach((c) => c.classList.remove("active"));
}

const PRESET_CARDS = {
  home: els.presetHome, film: els.presetFilm, minidv: els.presetMinidv, vhs: els.presetVhs
};
// Presets configure the FULL ffmpeg clean-up baseline (so you don't have to hand-pick deblock etc.).
// They deliberately DON'T touch AI upscale/DPIR, the Tier-2 restoration plugins, or 10-bit — those
// stay your choice. AI "Live-action 2×" is the big quality lever; turn it on after picking a preset.
const PRESETS = {
  home:   { deinterlace: "bwdif", deblock: true,  deband: true,  denoise: "light",  sharpen: true,  grain: "off",   stabilise: false, deflicker: false, autoColour: false, audioClean: false, audioLoudnorm: false, audioDeess: false, codec: "x265", crf: "20", preset: "medium" },
  film:   { deinterlace: "off",   deblock: false, deband: false, denoise: "off",    sharpen: false, grain: "off",   stabilise: false, deflicker: false, autoColour: false, audioClean: false, audioLoudnorm: false, audioDeess: false, codec: "x265", crf: "18", preset: "slow"   },
  minidv: { deinterlace: "bwdif", deblock: true,  deband: true,  denoise: "light",  sharpen: true,  grain: "off",   stabilise: false, deflicker: false, autoColour: false, audioClean: true,  audioLoudnorm: true,  audioDeess: false, codec: "x265", crf: "20", preset: "medium" },
  vhs:    { deinterlace: "bwdif", deblock: true,  deband: true,  denoise: "strong", sharpen: false, grain: "light", stabilise: false, deflicker: true,  autoColour: false, audioClean: true,  audioLoudnorm: true,  audioDeess: false, codec: "x265", crf: "21", preset: "medium" }
};
function applyPreset(which) {
  clearPresetActive();
  if (PRESET_CARDS[which]) PRESET_CARDS[which].classList.add("active");
  // Announce the selection, not just paint it. Without aria-pressed every preset card reads
  // the same to assistive tech whether or not it is the one in effect.
  Object.keys(PRESET_CARDS).forEach((k) => {
    if (PRESET_CARDS[k]) PRESET_CARDS[k].setAttribute("aria-pressed", String(k === which));
  });
  const p = PRESETS[which];
  if (p) {
    els.deinterlace.value = p.deinterlace;
    els.deblock.checked = p.deblock;
    els.deband.checked = p.deband;
    els.denoise.value = p.denoise;
    els.sharpen.checked = p.sharpen;
    els.grain.value = p.grain;
    els.stabilise.checked = p.stabilise;
    els.deflicker.checked = p.deflicker;
    els.autocolour.checked = p.autoColour;
    els.audioclean.checked = p.audioClean;
    els.audioloudnorm.checked = p.audioLoudnorm;
    els.audiodeess.checked = p.audioDeess;
    els.codec.value = p.codec;
    els.crf.value = p.crf;
    els.preset.value = p.preset;
  }
  els.crfLabel.textContent = els.crf.value;
  saveUi();
}
els.presetHome.addEventListener("click", () => applyPreset("home"));
els.presetFilm.addEventListener("click", () => applyPreset("film"));
els.presetMinidv.addEventListener("click", () => applyPreset("minidv"));
els.presetVhs.addEventListener("click", () => applyPreset("vhs"));

function applyOpts(o) {
  if (o.container) els.container.value = o.container;
  if (o.codec) els.codec.value = o.codec;
  if (o.crf) { els.crf.value = o.crf; els.crfLabel.textContent = o.crf; }
  if (o.preset) els.preset.value = o.preset;
  if (o.gpuMode) els.gpu.value = o.gpuMode;
  els.tenbit.checked = !!o.tenBit;
  if (o.deinterlace) els.deinterlace.value = o.deinterlace;
  els.deblock.checked = !!o.deblock;
  els.deband.checked = !!o.deband;
  if (o.denoise) els.denoise.value = o.denoise;
  els.sharpen.checked = !!o.sharpen;
  if (o.targetHeight) els.height.value = o.targetHeight;
  if (o.grain) els.grain.value = o.grain;
  els.stabilise.checked = !!o.stabilise;
  if (o.aiUpscale && els.aiUpscale) els.aiUpscale.value = o.aiUpscale;
  if (o.aiDpir && els.aiDpir) els.aiDpir.value = o.aiDpir;
  if (o.aiRife && els.aiRife) els.aiRife.value = o.aiRife;
  els.deflicker.checked = !!o.deflicker;
  els.autocolour.checked = !!o.autoColour;
  els.audioclean.checked = !!o.audioClean;
  els.audioloudnorm.checked = !!o.audioLoudnorm;
  els.audiodeess.checked = !!o.audioDeess;
  els.removedust.checked = !!o.removeDust;
  els.removescratches.checked = !!o.removeScratches;
  if (o.mcDenoise) els.mcdenoise.value = o.mcDenoise;
  els.derainbow.checked = !!o.deRainbow;
  els.filmweave.checked = !!o.filmWeave;
  if (o.outputDir !== undefined) els.outdir.value = o.outputDir;
  if (o.autoOpenPreview === false) els.autoopen.checked = false;
  els.hdr.checked = !!o.hdr && hdrVerified;
}

function renderProfiles() {
  els.profileChips.innerHTML = "";
  Object.keys(profiles).sort().forEach((name) => {
    const chip = makeChip("profile-chip", name);
    chip.title = "Apply profile “" + name + "”";
    const del = document.createElement("button");
    del.className = "del"; del.type = "button"; del.textContent = "×";
    del.title = "Delete this profile";
    del.addEventListener("click", async (e) => {
      e.stopPropagation();
      const r = await pywebview.api.delete_profile(name);
      profiles = r.profiles || {};
      renderProfiles();
    });
    chip.addEventListener("click", () => {
      clearPresetActive();
      chip.classList.add("active");
      applyOpts(profiles[name]);
      saveUi();
      status("Profile “" + name + "” applied.", "success");
    });
    chip.appendChild(del);
    els.profileChips.appendChild(chip);
  });
}

els.profileSave.addEventListener("click", async () => {
  const name = els.profileName.value.trim();
  if (!name) { status("Give the profile a name first.", "warn"); return; }
  const r = await pywebview.api.save_profile(name, collectOpts());
  if (r.error) { status(r.error, "error"); return; }
  profiles = r.profiles || {};
  renderProfiles();
  els.profileName.value = "";
  status("Profile “" + name + "” saved.", "success");
});

els.profileExport.addEventListener("click", async () => {
  const r = await pywebview.api.export_profiles();
  if (r.cancelled) return;
  if (r.error) { status(r.error, "warn"); return; }
  if (r.ok) status("Exported " + r.count + " profile(s).", "success");
});
els.profileImport.addEventListener("click", async () => {
  const r = await pywebview.api.import_profiles();
  if (r.cancelled) return;
  if (r.error) { status(r.error, "error"); return; }
  if (r.ok) {
    profiles = r.profiles || {};
    renderProfiles();
    status("Imported " + r.added + " profile(s).", "success");
  }
});

/* ---- events from Python ---- */
window.CE = {
  onEvent(e) {
    if (e.type === "progress") {
      els.progressCard.hidden = false;
      els.progressPhase.textContent =
        e.kind === "preview" ? "Preview render" :
        e.kind === "hdrcheck" ? "HDR check" :
        e.kind === "clip" ? "Range render" :
        e.kind === "image" ? "Image enhance" :
        e.kind === "batch" ? "Batch — current image" :
        e.kind === "compare" ? "A/B compare" : "Full render";
      const ind = !e.percent && e.percent !== 0 ? true : e.percent <= 0;
      els.progressFill.classList.toggle("indeterminate", ind);
      if (!ind) els.progressFill.style.width = Math.max(2, e.percent) + "%";
      els.progressPct.textContent = ind ? "" : Math.round(e.percent) + "%";
      els.progressDetail.textContent = (e.detail || "") + (e.note ? "   · " + e.note : "");
    } else if (e.type === "gpu") {
      const g = e.hevc || e.h264;
      els.dotGpu.className = "env-dot " + (g ? "ok" : "warn");
      els.gpuName.textContent = g ? g.toUpperCase() : "CPU only";
    } else if (e.type === "done") {
      setRunning(false);
      lastOutput = e.file;
      if (e.kind === "preview") previewedKeys.add(optsKey());
      els.progressFill.classList.remove("indeterminate");
      els.progressFill.style.width = "100%";
      els.progressPct.textContent = "100%";
      els.progressPhase.textContent = "Complete";
      els.progressDetail.textContent = e.file;
      els.doneRow.hidden = e.kind === "image";   // images get their own buttons on the result card
      if (e.kind === "image") {
        imgOutput = e.file;
        status("Image enhanced — check the 1:1 view before you trust it.", "success");
        buildCompare();
      } else {
        status(e.kind === "preview" ? "Preview ready." :
               e.kind === "compare" ? "A/B comparison ready." : "Render complete.", "success");
      }
    } else if (e.type === "hdr-verified") {
      setRunning(false);
      hdrVerified = true;
      reflectHdr();
      lastOutput = e.file;
      els.doneRow.hidden = false;
      status("HDR check PASSED - HDR unlocked. Watch the test file to judge the look.", "success");
    } else if (e.type === "image-preview") {
      // Two staleness guards, because the token alone isn't enough: Python drops superseded
      // previews, but a preview that was already in flight for the PREVIOUS image can still be
      // mid-push when a new one is set. Match on path too.
      if (!imgFile || e.path !== imgFile.path) return;
      if (e.error) {
        els.imgPreviewWrap.hidden = true;
        els.imgPreviewNote.textContent = e.error;
        return;
      }
      els.imgPreview.src = e.uri;
      els.imgPreviewWrap.hidden = false;
      els.imgPreviewNote.textContent =
        "preview " + e.pw + "×" + e.ph + " · " + Math.round(e.bytes / 1024) + " KB";
    } else if (e.type === "folder-scan") {
      if (e.dir !== batchScanDir) return;
      els.imgFolderMeta.textContent = "Scanning… " + e.done + " of " + e.total;
    } else if (e.type === "folder-scanned") {
      if (e.dir !== batchScanDir) return;
      if (e.error) { status(e.error, "error"); clearBatch(); els.imgDropEmpty.hidden = false; return; }
      if (!e.files.length) {
        status("No images in that folder. (Top-level only — subfolders aren't scanned.)", "warn");
        clearBatch();
        els.imgDropEmpty.hidden = false;
        return;
      }
      imgBatch = { dir: e.dir, name: e.name, files: e.files, probed: e.probed, probeLimit: e.probeLimit };
      els.imgFolderCard.hidden = false;
      els.imgFolderName.textContent = e.name;
      updateBatchUi();
      setRunning(false);
    } else if (e.type === "batch") {
      els.imgBatchProgress.hidden = false;
      els.imgBatchPhase.textContent = e.index + " of " + e.total + " · " + e.name;
      els.imgBatchFill.classList.remove("indeterminate");
      els.imgBatchFill.style.width = Math.max(2, e.percent) + "%";
      els.imgBatchTiming.textContent = mmss(e.elapsed) +
        (e.eta ? " · ETA ~" + mmss(e.eta) : "") +
        (e.failed ? " · " + e.failed + " skipped" : "");
      renderBatchList(e.index - 1, batchResults);
    } else if (e.type === "batch-item") {
      batchResults[e.path] = e.status;
    } else if (e.type === "batch-done") {
      batchRunning = false;
      setRunning(false);
      els.progressCard.hidden = true;
      els.imgBatchProgress.hidden = true;
      // Rebuild from the authoritative summary rather than trusting the running tally - a dropped
      // 'batch-item' would otherwise leave a row permanently unmarked.
      batchResults = {};
      e.ok.forEach((o) => { batchResults[o.path] = "done"; });
      e.failed.forEach((f) => { batchResults[f.path] = "failed"; });
      renderBatchList(-1, batchResults);
      renderBatchSummary(e);
      status(e.cancelled
        ? "Batch cancelled — " + e.ok.length + " of " + e.total + " finished. See the summary."
        : e.failed.length
          ? "Batch done — " + e.ok.length + " enhanced, " + e.failed.length + " skipped. See the summary."
          : "Batch done — all " + e.ok.length + " enhanced.",
      e.cancelled || e.failed.length ? "warn" : "success");
    } else if (e.type === "error") {
      batchRunning = false;
      setRunning(false);
      els.progressCard.hidden = true;
      els.imgBatchProgress.hidden = true;
      status(e.message || "Job failed.", "error");
    } else if (e.type === "cancelled") {
      batchRunning = false;
      setRunning(false);
      els.progressCard.hidden = true;
      status("Cancelled.", "warn");
    } else if (e.type === "warn") {
      status(e.message, "warn");
    } else if (e.type === "ai-install") {
      els.progressCard.hidden = false;
      els.progressPhase.textContent = "Installing AI pack";
      const ind = e.percent === undefined || e.percent < 0;
      els.progressFill.classList.toggle("indeterminate", ind);
      if (!ind) els.progressFill.style.width = Math.max(2, e.percent) + "%";
      els.progressPct.textContent = ind ? "" : Math.round(e.percent) + "%";
      els.progressDetail.textContent = e.detail || "";
    } else if (e.type === "ai-ready") {
      setRunning(false);
      els.progressCard.hidden = true;
      reflectAi(true);
      status("AI pack installed. Pick a model under AI enhance and preview.", "success");
    } else if (e.type === "restore-install") {
      els.progressCard.hidden = false;
      els.progressPhase.textContent = "Installing restoration pack";
      const ind = e.percent === undefined || e.percent < 0;
      els.progressFill.classList.toggle("indeterminate", ind);
      if (!ind) els.progressFill.style.width = Math.max(2, e.percent) + "%";
      els.progressPct.textContent = ind ? "" : Math.round(e.percent) + "%";
      els.progressDetail.textContent = e.detail || "";
    } else if (e.type === "restore-ready") {
      setRunning(false);
      els.progressCard.hidden = true;
      reflectRestore(true);
      status("Restoration pack installed — dust/scratch, MC-denoise, de-rainbow and film-weave are ready.", "success");
    } else if (e.type === "dropped") {
      // A file was dropped onto the window; Python probed it, routed it by extension and sent the
      // result here. Drop a photo and the app flips to Images by itself.
      if (!e.info) return;
      if (e.info.error) { status(e.info.error, "error"); return; }
      // A dropped FOLDER goes through the same startScan() a picked one does - Python only tells
      // us it's a directory; the scan itself has exactly one implementation.
      if (e.mode === "folder") { startScan(e.info.dir); }
      else if (e.mode === "images") { setMode("images"); setImgFile(e.info); }
      else { setMode("video"); setFile(e.info); }
    }
  }
};

function reflectAi(ready) {
  els.aiBadge.textContent = ready ? "ready" : "not installed";
  els.aiBadge.className = "badge " + (ready ? "ok" : "warn");
  els.aiInstaller.hidden = ready;
  els.aiControls.hidden = !ready;
  // Images ride the same vs-mlrt stack, so the same gate applies.
  els.imgAiBadge.textContent = ready ? "ready" : "not installed";
  els.imgAiBadge.className = "badge " + (ready ? "ok" : "warn");
  els.imgAiGate.hidden = ready;
  updateAiDesc();
}

function reflectRestore(ready) {
  els.restoreBadge.textContent = ready ? "ready" : "basic";
  els.restoreBadge.className = "badge " + (ready ? "ok" : "warn");
  els.restoreInstaller.hidden = ready;
  els.restoreControls.hidden = !ready;
}

/* ---- actions ---- */
async function browse() {
  const info = await pywebview.api.pick_file();
  if (info) setFile(info);
}
els.browseBtn.addEventListener("click", browse);
els.changeFile.addEventListener("click", browse);

function startJob(mode, extra) {
  if (!file || running) return;
  setRunning(true);
  els.progressCard.hidden = false;
  els.progressFill.classList.add("indeterminate");
  els.progressDetail.textContent = "";
  els.progressPhase.textContent = "Starting…";
  const previewStart = file.duration ? file.duration * parseInt(els.previewStart.value, 10) / 100 : 0;
  const payload = Object.assign({ path: file.path, opts: collectOpts(), mode, previewStart }, extra || {});
  bridge(pywebview.api.start(payload));
}
els.previewBtn.addEventListener("click", () => startJob("preview"));
els.compareBtn.addEventListener("click", () => startJob("compare"));

els.rangeBtn.addEventListener("click", () => {
  if (!file || running) return;
  const start = parseTime(els.rangeStart.value || "0");
  let end = els.rangeEnd.value.trim() ? parseTime(els.rangeEnd.value) : (file.duration || 0);
  if (isNaN(start) || isNaN(end)) { status("Range times must look like 1:30 or 90 (seconds).", "warn"); return; }
  if (start < 0) { status("Range start can't be negative.", "warn"); return; }
  if (file.duration && start >= file.duration) {
    status("Range start (" + mmss(start) + ") is at or past the end of this " + mmss(file.duration) + " video.", "warn");
    return;
  }
  if (file.duration) end = Math.min(end, file.duration);
  if (end - start < 0.5) { status("Range end must be at least half a second after the start.", "warn"); return; }
  startJob("clip", { rangeStart: start, rangeDur: end - start });
});

els.renderBtn.addEventListener("click", () => {
  const o = collectOpts();
  // Long-run sanity nudges (non-blocking — your call, your hours).
  if (o.denoise === "nlmeans" && file && file.duration > 900) {
    status("Best denoise (nlmeans) is CPU-bound — on a video this long expect MANY hours. " +
           "Preview first, or use Strong.", "warn");
  } else if (!previewedKeys.has(optsKey())) {
    status("Tip: you haven't previewed this file with these exact settings — a 30 s preview is cheap insurance.", "warn");
  }
  startJob("run");
});

els.cancelBtn.addEventListener("click", () => pywebview.api.cancel());
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && running) pywebview.api.cancel();
});
els.hdrCheckBtn.addEventListener("click", () => startJob("hdrcheck"));
els.openResult.addEventListener("click", () => lastOutput && pywebview.api.open_file(lastOutput));
els.showFolder.addEventListener("click", () => lastOutput && pywebview.api.open_path(lastOutput));
els.openLog.addEventListener("click", () => pywebview.api.open_log());
els.pickOutdir.addEventListener("click", async () => {
  const d = await pywebview.api.pick_folder();
  if (d) { els.outdir.value = d; saveUi(); }
});
els.aiInstallBtn.addEventListener("click", () => {
  setRunning(true);
  els.progressCard.hidden = false;
  bridge(pywebview.api.install_ai());
});
els.aiFolderBtn.addEventListener("click", () => aiModelsDir && pywebview.api.open_path(aiModelsDir));
els.restoreInstallBtn.addEventListener("click", () => {
  setRunning(true);
  els.progressCard.hidden = false;
  bridge(pywebview.api.install_restoration());
});
/* Diagnostics: assemble the environment + the tail of the log and put it on the clipboard,
   so a GPU/driver problem can be reported with real data instead of "it didn't work". */
els.diagBtn.addEventListener("click", async () => {
  const r = await bridge(pywebview.api.diagnostics(), () => {});
  if (!r || !r.text) return;
  try {
    await navigator.clipboard.writeText(r.text);
    status("Diagnostics copied to the clipboard.", "success");
  } catch (err) {
    status("Couldn't reach the clipboard - open the log instead (" + err + ").", "warn");
  }
});
[els.deflicker, els.autocolour, els.audioclean, els.audioloudnorm, els.audiodeess, els.removedust,
 els.removescratches, els.mcdenoise, els.derainbow, els.filmweave]
  .forEach((el) => el.addEventListener("change", () => { clearPresetActive(); saveUi(); }));
const AI_UP_DESC = {
  off: "No AI upscaling (use Resize for plain scaling).",
  liveaction2x: "⚠ NON-COMMERCIAL USE ONLY — this model is CC-BY-NC-SA. Fine for your own footage; using it on anything you're paid for is a licence breach, whatever Comet Enhancer's own licence says. Quality-wise it's the best option for real footage: a SPAN model trained on live-action film/video that fixes compression, blur and halos at 2× while keeping detail. Fast + light (~1.7 MB, fetched on first use). See THIRD-PARTY-NOTICES.md.",
  animevideo2x: "Fast 2× neural upscaler. Anime-trained, so on live action it can look a touch smooth/plasticky — good for a quick test.",
  cugan2x: "2× neural upscaler with more detail than AnimeVideo, but slower. Also anime-trained.",
  custom: "Advanced — you don't need this. Only for running your OWN .onnx model dropped into the custom folder. For normal use pick Live-action 2× instead."
};
const AI_DPIR_DESC = {
  off: "",
  deblock: "Neural removal of compression blocking (the 'squares' on DVD/MPEG). Cleaner than the ffmpeg Deblock filter.",
  denoise: "Neural denoise for tape/sensor grain — gentler on detail than the ffmpeg denoise, but heavier.",
  both: "Runs both neural passes — deblock then denoise. Best for messy DVD/tape, but about double the AI time."
};
const AI_RIFE_DESC = {
  off: "",
  "2x": "Interpolates extra frames → doubles the frame rate for smoother motion. Great on choppy old footage. Keeps the same duration; heavier render.",
  "4x": "Quadruples the frame rate (e.g. 24→96 fps). Very smooth, but slow and only worth it for low-fps sources."
};
function updateAiDesc() {
  if (els.aiUpDesc) els.aiUpDesc.textContent = AI_UP_DESC[els.aiUpscale.value] || "";
  if (els.aiDpirDesc) els.aiDpirDesc.textContent = AI_DPIR_DESC[els.aiDpir.value] || "";
  if (els.aiRifeDesc) els.aiRifeDesc.textContent = AI_RIFE_DESC[els.aiRife.value] || "";
}
[els.aiUpscale, els.aiDpir, els.aiRife].forEach((el) =>
  el.addEventListener("change", () => { clearPresetActive(); updateAiDesc(); saveUi(); }));

/* ---- drag & drop ----
   On WebView2 the dropped file's real path is NOT visible to JS (browser security). pywebview
   captures it natively and hands it to the PYTHON drop handler (app.py _on_drop), which probes it
   and pushes a "dropped" event handled in CE.onEvent below. Here JS only does the hover highlight
   and prevents the WebView from navigating to the dropped file. */
function hoverZone(on) {
  // Highlight whichever zone is actually on screen - Python routes by extension either way, so a
  // photo dropped in Video mode still lands correctly.
  const z = mode === "images" ? els.imgDropZone : els.dropZone;
  els.dropZone.classList.remove("over");
  els.imgDropZone.classList.remove("over");
  if (on) z.classList.add("over");
}
["dragenter", "dragover"].forEach((ev) =>
  window.addEventListener(ev, (e) => { e.preventDefault(); if (!running) hoverZone(true); }));
window.addEventListener("dragleave", (e) => {
  if (e.relatedTarget === null) hoverZone(false);   // left the window
});
window.addEventListener("drop", (e) => { e.preventDefault(); hoverZone(false); });

/* ---- form wiring ---- */
els.crf.addEventListener("input", () => { els.crfLabel.textContent = els.crf.value; });
els.previewStart.addEventListener("input", updatePreviewLabel);
[els.container, els.codec, els.crf, els.preset, els.gpu, els.tenbit, els.deinterlace, els.deblock,
 els.deband, els.denoise, els.sharpen, els.height, els.grain, els.stabilise, els.hdr, els.autoopen]
  .forEach((el) => el.addEventListener("change", () => { clearPresetActive(); saveUi(); }));

function reflectHdr() {
  if (hdrVerified) {
    els.hdr.disabled = false;
    els.hdrBadge.textContent = "verified";
    els.hdrBadge.className = "badge ok";
    els.hdrHint.textContent = "HDR check passed on this machine. It remains an approximation - preview before committing.";
  } else {
    els.hdr.disabled = true;
    els.hdr.checked = false;
  }
}

/* ---- init ---- */
async function init() {
  const env = await pywebview.api.env_info();
  els.version.textContent = "v" + env.version;
  els.dotFfmpeg.className = "env-dot " + (env.ffmpeg ? "ok" : "bad");
  els.dotGpu.className = "env-dot";           // resolves via the async "gpu" event
  els.gpuName.textContent = "GPU…";
  els.dotHdr.className = "env-dot " + (env.libplacebo ? (env.hdrVerified ? "ok" : "warn") : "bad");
  hdrVerified = !!env.hdrVerified;
  hdrAvailable = !!env.libplacebo;
  reflectHdr();
  if (!hdrAvailable) {
    els.hdrCheckBtn.disabled = true;
    els.hdrHint.textContent = "This ffmpeg build has no libplacebo - HDR unavailable.";
  }
  reflectAi(!!env.aiReady);
  reflectRestore(!!env.restorationReady);
  // imagesReady is false against an engine that predates the image contract - say so up front
  // rather than letting Enhance be the thing that discovers it.
  imagesReady = env.imagesReady !== false;
  els.imgEngineGate.hidden = imagesReady;
  aiModelsDir = env.aiModelsDir || null;
  batchSecPerMp = env.batchSecPerMp || null;
  profiles = env.profiles || {};
  renderProfiles();
  renderRecents(env.recent);
  applyOpts(env.settings || {});
  applyImgOpts(env.settings || {});
  els.crfLabel.textContent = els.crf.value;
  updateOutputName();
  updateAiDesc();
  updateImgDesc();
  setMode((env.settings || {}).mode === "images" ? "images" : "video");
}

window.addEventListener("pywebviewready", init);
