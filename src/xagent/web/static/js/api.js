// AI Generated Start
const API = "";

function $(id) {
  return document.getElementById(id);
}

function formatApiError(data, statusText) {
  const detail = data?.detail;
  if (Array.isArray(detail)) {
    return detail.map((x) => x.msg || JSON.stringify(x)).join("; ");
  }
  if (detail && typeof detail === "object") {
    return JSON.stringify(detail);
  }
  return detail || data?.raw || statusText || "请求失败";
}

async function api(path, options = {}) {
  const { signal, ...fetchOpts } = options;
  const res = await fetch(`${API}${path}`, { ...fetchOpts, signal });
  const text = await res.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = { raw: text };
  }
  if (!res.ok) {
    throw new Error(formatApiError(data, res.statusText));
  }
  return data;
}
// AI Generated End
