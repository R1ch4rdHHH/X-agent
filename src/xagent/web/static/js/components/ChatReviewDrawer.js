// AI Generated Start
const ChatReviewDrawer = {
  init() {
    const panel = $("detail-tab-review");
    if (!panel || panel.dataset.drawerReady) return;
    panel.dataset.drawerReady = "1";
    panel.classList.add("review-layout");
    const card = panel.querySelector(".card");
    if (!card) return;
    card.classList.add("review-main");
    const drawer = document.createElement("aside");
    drawer.id = "review-drawer";
    drawer.className = "review-drawer";
    drawer.innerHTML = `
      <div class="review-drawer-head">
        <strong>审查助手</strong>
        <button type="button" id="review-drawer-pin" class="btn btn-ghost btn-sm" title="钉住抽屉">📌</button>
        <button type="button" id="review-drawer-close" class="btn btn-ghost btn-sm hidden-mobile">收起</button>
      </div>
      <div id="review-drawer-body" class="review-drawer-body"></div>`;
    panel.querySelector(".execution-panel")?.appendChild(drawer);
    $("review-drawer-pin")?.addEventListener("click", () => {
      drawer.classList.toggle("pinned");
      localStorage.setItem("xagent:review_drawer_pinned", drawer.classList.contains("pinned") ? "1" : "0");
    });
    if (localStorage.getItem("xagent:review_drawer_pinned") === "1") drawer.classList.add("pinned");
    $("review-drawer-close")?.addEventListener("click", () => drawer.classList.add("collapsed"));
  },

  syncMessages() {
    const chat = $("hist-review-chat");
    const body = $("review-drawer-body");
    if (!chat || !body) return;
    body.innerHTML = chat.innerHTML;
  },
};
// AI Generated End
