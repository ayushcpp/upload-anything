"use strict";

const fileInput = document.getElementById("file-input");
const dropzone = document.getElementById("dropzone");
const dropzoneHint = document.getElementById("dropzone-hint");
const queueSection = document.getElementById("queue-section");
const queueList = document.getElementById("queue");
const queueCount = document.getElementById("queue-count");
const storedList = document.getElementById("stored");
const storedCount = document.getElementById("stored-count");
const storedEmpty = document.getElementById("stored-empty");

const SIZE_UNITS = ["B", "KB", "MB", "GB", "TB"];

let maxUploadBytes = Infinity;
// Uploads run one after another by chaining each onto this promise, so a
// slow machine or network is never asked to handle several files at once.
let uploadChain = Promise.resolve();

function formatSize(bytes) {
  let value = bytes;
  let unitIndex = 0;
  while (value >= 1024 && unitIndex < SIZE_UNITS.length - 1) {
    value /= 1024;
    unitIndex += 1;
  }
  const decimals = unitIndex === 0 ? 0 : 1;
  return `${value.toFixed(decimals)} ${SIZE_UNITS[unitIndex]}`;
}

function createFileItem(name, detailText) {
  const item = document.createElement("li");
  const row = document.createElement("div");
  const nameElement = document.createElement("span");
  const detailElement = document.createElement("span");

  row.className = "file-row";
  nameElement.className = "file-name";
  detailElement.className = "file-detail";
  // textContent, never innerHTML: file names come from outside and must not
  // be interpreted as HTML.
  nameElement.textContent = name;
  detailElement.textContent = detailText;

  row.append(nameElement, detailElement);
  item.append(row);
  return { item, detailElement };
}

function createProgressBar() {
  const track = document.createElement("div");
  const fill = document.createElement("div");
  track.className = "progress-track";
  fill.className = "progress-fill";
  track.append(fill);
  return { track, fill };
}

async function loadUploadLimit() {
  try {
    const response = await fetch("/api/status");
    const status = await response.json();
    maxUploadBytes = status.max_upload_bytes;
    dropzoneHint.textContent = `Any file, up to ${formatSize(maxUploadBytes)} each`;
  } catch {
    // Without the limit the page still works: the server enforces it anyway.
  }
}

async function refreshStoredFiles() {
  let files;
  try {
    const response = await fetch("/api/files");
    files = await response.json();
  } catch {
    return;
  }
  storedList.replaceChildren(
    ...files.map((file) => createFileItem(file.name, formatSize(file.size)).item),
  );
  storedCount.textContent = files.length > 0 ? files.length : "";
  storedEmpty.hidden = files.length > 0;
}

function describeFailure(request) {
  try {
    return JSON.parse(request.responseText).detail;
  } catch {
    return `Failed (${request.status})`;
  }
}

// XMLHttpRequest instead of fetch because fetch cannot report upload progress.
function sendFile(file, onProgress) {
  return new Promise((resolve, reject) => {
    const request = new XMLHttpRequest();
    request.open("PUT", `/api/files/${encodeURIComponent(file.name)}`);
    request.upload.addEventListener("progress", (event) => {
      if (event.lengthComputable) {
        onProgress(event.loaded / event.total);
      }
    });
    request.addEventListener("load", () => {
      if (request.status === 201) {
        resolve(JSON.parse(request.responseText));
      } else {
        reject(new Error(describeFailure(request)));
      }
    });
    request.addEventListener("error", () => reject(new Error("Connection lost")));
    request.send(file);
  });
}

async function uploadOne(file, detailElement, progress) {
  detailElement.textContent = "0%";
  try {
    const stored = await sendFile(file, (fraction) => {
      progress.fill.style.width = `${fraction * 100}%`;
      detailElement.textContent = `${Math.round(fraction * 100)}%`;
    });
    detailElement.textContent = `✓ ${formatSize(stored.size)}`;
    detailElement.classList.add("done");
  } catch (error) {
    detailElement.textContent = error.message;
    detailElement.classList.add("failed");
  }
  progress.track.remove();
  await refreshStoredFiles();
}

function queueFile(file) {
  const { item, detailElement } = createFileItem(file.name, "Waiting");
  queueList.prepend(item);
  queueSection.hidden = false;
  queueCount.textContent = queueList.children.length;

  if (file.size > maxUploadBytes) {
    detailElement.textContent = `Too large · limit ${formatSize(maxUploadBytes)}`;
    detailElement.classList.add("failed");
    return;
  }

  const progress = createProgressBar();
  item.append(progress.track);
  uploadChain = uploadChain.then(() => uploadOne(file, detailElement, progress));
}

function queueFiles(files) {
  for (const file of files) {
    queueFile(file);
  }
}

fileInput.addEventListener("change", () => {
  queueFiles(fileInput.files);
  // Clear the selection so picking the same file again still fires "change".
  fileInput.value = "";
});

// Drag and drop, for when the page is opened on a computer.
for (const eventName of ["dragenter", "dragover"]) {
  dropzone.addEventListener(eventName, (event) => {
    event.preventDefault();
    dropzone.classList.add("dragging");
  });
}
for (const eventName of ["dragleave", "drop"]) {
  dropzone.addEventListener(eventName, (event) => {
    event.preventDefault();
    dropzone.classList.remove("dragging");
  });
}
dropzone.addEventListener("drop", (event) => {
  queueFiles(event.dataTransfer.files);
});

loadUploadLimit();
refreshStoredFiles();
