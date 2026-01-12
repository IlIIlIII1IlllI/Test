const defaultSettings = {
  "randomSeed": 1,
  "kMeansNrOfClusters": 16,
  "kMeansMinDeltaDifference": 1,
  "kMeansClusteringColorSpace": "RGB",
  "kMeansColorRestrictions": [],
  "colorAliases": {},

  "narrowPixelStripCleanupRuns": 3,

  "removeFacetsSmallerThanNrOfPoints": 20,
  "removeFacetsFromLargeToSmall": true,
  "maximumNumberOfFacets": 10000000,

  "nrOfTimesToHalveBorderSegments": 2,

  "resizeImageIfTooLarge": true,
  "resizeImageWidth": 2048,
  "resizeImageHeight": 2048,
  "resizeMaxTotalPixels": 1500000,
  "resizePreferMaxPixelsOverDimensions": true,

  "debugStoreFacetPixels": false,

  "outputProfiles": [
    { "name": "full", "svgShowLabels": true,  "svgFillFacets": true,  "svgShowBorders": true,  "svgSizeMultiplier": 3, "svgBorderStrokeWidth": 1.0, "svgFontSize": 50, "svgFontColor": "#333" },
    { "name": "bordersLabels", "svgShowLabels": true, "svgFillFacets": false, "svgShowBorders": true, "svgSizeMultiplier": 3, "svgBorderStrokeWidth": 1.0, "svgFontSize": 50, "svgFontColor": "#333" },
    { "name": "bordersOnly", "svgShowLabels": false, "svgFillFacets": false, "svgShowBorders": true, "svgSizeMultiplier": 3, "svgBorderStrokeWidth": 1.0, "svgFontSize": 50, "svgFontColor": "#333" },
    { "name": "colorsOnly", "svgShowLabels": false, "svgFillFacets": true,  "svgShowBorders": false, "svgSizeMultiplier": 3, "svgBorderStrokeWidth": 1.0, "svgFontSize": 50, "svgFontColor": "#333" }
  ]
};

document.getElementById("settings").value = JSON.stringify(defaultSettings, null, 2);

function setMeta(meta) {
  const el = document.getElementById("meta");
  if (!meta) { el.textContent = ""; return; }
  el.textContent = `W×H: ${meta.width}×${meta.height} | Facets: ${meta.numFacets} | KMeans it: ${meta.kmeansIterations} | Cleanup replaced: ${meta.narrowCleanupReplaced}`;
}


document.getElementById("run").addEventListener("click", async () => {
  const fileInput = document.getElementById("file");
  const profile = document.getElementById("profile").value;
  const settingsJson = document.getElementById("settings").value;

  if (!fileInput.files.length) {
    alert("Bitte ein Bild auswählen.");
    return;
  }

  const fd = new FormData();
  fd.append("image", fileInput.files[0]);
  fd.append("settings_json", settingsJson);
  fd.append("output_profile", profile);

  const res = await fetch("/api/process", { method: "POST", body: fd });
  if (!res.ok) {
    const text = await res.text();
    alert("Fehler: " + text);
    return;
  }

  const data = await res.json();

  document.getElementById("preview").innerHTML = data.svg;

  document.getElementById("prev_resized").src = data.previews.resized;
  document.getElementById("prev_quantized").src = data.previews.quantized;
  document.getElementById("prev_facets").src = data.previews.facets;
  document.getElementById("prev_facets_reduced").src = data.previews.facets_reduced;
  document.getElementById("prev_borders").src = data.previews.borders;

  setMeta(data.meta);

  const blob = new Blob([data.svg], { type: "image/svg+xml" });
  const url = URL.createObjectURL(blob);
  document.getElementById("download").href = url;
});
