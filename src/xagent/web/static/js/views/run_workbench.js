// AI Generated Start
const RunWorkbenchView = {
  render(detail) {
    const snapshot = detail?.snapshot || {};
    ActionFeedbackBar.render($("action-feedback-host"), detail);
    SectionProgressStepper.render($("section-progress-host"), snapshot.sections || detail?.sections || []);
    MissionEventTimeline.render($("mission-events-host"), snapshot.events || detail?.events || []);
    BlockingIssueCard.render($("blocking-issues-host"), snapshot.attention_queue || detail?.attention_queue || []);
  },
};
// AI Generated End
