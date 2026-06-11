// AI Generated Start
const CodePanel = {
  highlight(el, lang) {
    if (!el) return;
    el.classList.add(`language-${lang || "python"}`);
    if (typeof Prism !== "undefined") {
      Prism.highlightElement(el);
    }
  },

  setPre(id, text, lang) {
    const el = $(id);
    if (!el) return;
    el.textContent = text || "（空）";
    el.classList.remove("hidden");
    this.highlight(el, lang);
  },

  applyTrainingPayload(payload) {
    $("training-code-meta").textContent = [
      payload.experiment_id,
      payload.runner_type,
      payload.in_topn_weights ? "Top-N 权重保留" : "",
    ]
      .filter(Boolean)
      .join(" · ");
    $("training-code-structure").textContent = payload.structure_text || "（无结构摘要）";
    this.highlight($("training-code-structure"), "json");
    if (payload.model_py) {
      this.setPre("training-code-model", payload.model_py, "python");
    }
    if (payload.train_py) {
      this.setPre("training-code-train", payload.train_py, "python");
    }
    if (payload.runner_py) {
      this.setPre("training-code-runner", payload.runner_py, "python");
    }
  },
};
// AI Generated End
