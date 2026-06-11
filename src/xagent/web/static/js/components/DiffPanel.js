// AI Generated Start
const DiffPanel = {
  async open(projectId, experimentId) {
    if (!projectId || !experimentId) return;
    let modal = $("code-diff-modal");
    if (!modal) {
      modal = document.createElement("div");
      modal.id = "code-diff-modal";
      modal.className = "modal-overlay hidden";
      modal.innerHTML = `
        <div class="modal-dialog modal-wide">
          <div class="modal-head"><h3>model.py Diff</h3><button type="button" class="btn btn-ghost btn-sm" id="diff-close">关闭</button></div>
          <p id="diff-labels" class="hint"></p>
          <div class="diff-columns">
            <pre id="diff-left" class="log-panel code-panel"></pre>
            <pre id="diff-right" class="log-panel code-panel"></pre>
          </div>
        </div>`;
      document.body.appendChild(modal);
      $("diff-close").addEventListener("click", () => modal.classList.add("hidden"));
      modal.addEventListener("click", (e) => {
        if (e.target === modal) modal.classList.add("hidden");
      });
    }
    modal.classList.remove("hidden");
    $("diff-left").textContent = "加载中…";
    $("diff-right").textContent = "";
    try {
      const data = await api(`/api/projects/${projectId}/experiments/${experimentId}/code-diff`);
      $("diff-labels").textContent = `${data.left_label} ↔ ${data.right_label}`;
      if (typeof Diff !== "undefined" && Diff.diffLines) {
        const parts = Diff.diffLines(data.left || "", data.right || "");
        let leftHtml = "";
        let rightHtml = "";
        parts.forEach((p) => {
          const cls = p.added ? "diff-add" : p.removed ? "diff-rm" : "";
          const line = escapeHtml(p.value);
          if (!p.added) leftHtml += `<span class="${cls}">${line}</span>`;
          if (!p.removed) rightHtml += `<span class="${cls}">${line}</span>`;
        });
        $("diff-left").innerHTML = leftHtml;
        $("diff-right").innerHTML = rightHtml;
      } else {
        $("diff-left").textContent = data.left;
        $("diff-right").textContent = data.right;
      }
    } catch (e) {
      $("diff-left").textContent = e.message || String(e);
    }
  },
};
// AI Generated End
