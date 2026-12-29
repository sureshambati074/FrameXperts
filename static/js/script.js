const videoUpload = document.getElementById("videoUpload");
const videoPreview = document.getElementById("videoPreview");
const videoName = document.getElementById("videoName");

const startTime = document.getElementById("startTime");
const endTime = document.getElementById("endTime");
const videoFilter = document.getElementById("videoFilter");

const applyFilter = document.getElementById("applyFilter");
const exportVideo = document.getElementById("exportVideo");

let currentVideoURL = null;
let uploadedFilename = null;

// 1. Upload video
videoUpload.addEventListener("change", async function () {
  const file = this.files[0];

  if (!file) return;

  if (!file.type.startsWith("video/")) {
    alert("Please select a valid video file.");
    return;
  }

  if (currentVideoURL) {
    URL.revokeObjectURL(currentVideoURL);
  }

  uploadedFilename = null;

  currentVideoURL = URL.createObjectURL(file);
  videoPreview.src = currentVideoURL;
  videoPreview.style.filter = "none";
  videoName.textContent = "Uploading: " + file.name;

  videoPreview.onloadedmetadata = function () {
    startTime.value = 0;
    endTime.value = videoPreview.duration.toFixed(2);
    endTime.max = videoPreview.duration;
  };

  const formData = new FormData();
  formData.append("video", file);

  try {
    const response = await fetch("/upload", {
      method: "POST",
      body: formData,
    });

    const result = await response.json();

    if (!response.ok) {
      throw new Error(result.error || "Upload failed");
    }

    uploadedFilename = result.filename;
    videoName.textContent = "Uploaded successfully: " + file.name;
  } catch (error) {
    videoName.textContent = "Upload failed: " + error.message;
    alert(error.message);
  }
});

// 2. Apply filter to preview
applyFilter.addEventListener("click", function () {
  const filters = {
    none: "none",
    grayscale: "grayscale(100%)",
    sepia: "sepia(100%)",
    contrast: "contrast(180%)",
  };

  videoPreview.style.filter = filters[videoFilter.value];
});

// 3. Trim and export video
exportVideo.addEventListener("click", async function () {
  if (!uploadedFilename) {
    alert("Please upload a video first.");
    return;
  }

  const start = Number(startTime.value);
  const end = Number(endTime.value);

  if (
    !Number.isFinite(start) ||
    !Number.isFinite(end) ||
    start < 0 ||
    end <= start ||
    end > videoPreview.duration
  ) {
    alert("Please enter valid start and end times.");
    return;
  }

  const formData = new FormData();

  formData.append("filename", uploadedFilename);
  formData.append("start", start);
  formData.append("end", end);
  formData.append("filter", videoFilter.value);

  exportVideo.disabled = true;
  exportVideo.textContent = "Processing...";

  try {
    const response = await fetch("/export", {
      method: "POST",
      body: formData,
    });

    const result = await response.json();

    if (!response.ok) {
      throw new Error(result.error || "Export failed");
    }

    const link = document.createElement("a");
    link.href = result.download_url;
    link.download = result.filename;
    document.body.appendChild(link);
    link.click();
    link.remove();

    alert("Video exported successfully!");
  } catch (error) {
    alert("Export failed: " + error.message);
  } finally {
    exportVideo.disabled = false;
    exportVideo.textContent = "Export Video";
  }
});
