"use strict";

const fileInput = document.getElementById("file-input");
const queueList = document.getElementById("queue");
const queueEmpty = document.getElementById("queue-empty");
const storedList = document.getElementById("stored");
const storedEmpty = document.getElementById("stored-empty");
const serverStatus = document.getElementById("server-status");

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

async function refreshServerStatus() {
  try {
    const response = await fetch("/api/status");
    const status = await response.json();
    maxUploadBytes = status.max_upload_bytes;
    serverStatus.textContent =
      `Connected to ${status.hostname} · ${formatSize(status.free_bytes)} free`;
  } catch {
    serverStatus.textContent = "Cannot reach the machine.";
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
  storedEmpty.hidden = files.length > 0;
}

function describeFailure(request) {
  if (request.status === 0) {
    return "Connection lost";
  }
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

async function uploadOne(file, detailElement, progressBar) {
  detailElement.textContent = "Sending…";
  try {
    const stored = await sendFile(file, (fraction) => {
      progressBar.value = fraction;
      detailElement.textContent = `${Math.round(fraction * 100)}%`;
    });
    detailElement.textContent = `Sent · ${formatSize(stored.size)}`;
    detailElement.classList.add("done");
  } catch (error) {
    detailElement.textContent = error.message;
    detailElement.classList.add("failed");
  }
  progressBar.remove();
  await Promise.all([refreshStoredFiles(), refreshServerStatus()]);
}

function queueFile(file) {
  const { item, detailElement } = createFileItem(file.name, "Waiting…");
  queueList.prepend(item);
  queueEmpty.hidden = true;

  if (file.size > maxUploadBytes) {
    detailElement.textContent = `Too large (limit ${formatSize(maxUploadBytes)})`;
    detailElement.classList.add("failed");
    return;
  }

  const progressBar = document.createElement("progress");
  progressBar.max = 1;
  progressBar.value = 0;
  item.append(progressBar);

  uploadChain = uploadChain.then(() => uploadOne(file, detailElement, progressBar));
}

fileInput.addEventListener("change", () => {
  for (const file of fileInput.files) {
    queueFile(file);
  }
  // Clear the selection so picking the same file again still fires "change".
  fileInput.value = "";
});

refreshServerStatus();
refreshStoredFiles();
