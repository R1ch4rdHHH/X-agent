// AI Generated Start
import { assign, setup } from "xstate";

export type CreateRunContext = {
  datasetPath: string;
  displayName: string;
  sessionId: string;
  businessGoal: string;
  intentDraft: unknown;
  error: string;
  importedFrom: string;
  skipToManifest: boolean;
};

export const createRunMachine = setup({
  types: {
    context: {} as CreateRunContext,
    events: {} as
      | { type: "EDIT_DATASET"; datasetPath: string; displayName: string }
      | { type: "SESSION_CREATED"; sessionId: string }
      | {
          type: "IMPORT_SESSION_CREATED";
          sessionId: string;
          importedFrom?: string;
          skipToManifest?: boolean;
        }
      | { type: "EDIT_GOAL"; businessGoal: string }
      | { type: "INTENT_READY"; draft: unknown }
      | { type: "CONFIRMED" }
      | { type: "SPEC_READY" }
      | { type: "BACK" }
      | { type: "FAIL"; error: string }
      | { type: "RESET" },
  },
}).createMachine({
  id: "createRun",
  initial: "dataset",
  context: {
    datasetPath: "",
    displayName: "",
    sessionId: "",
    businessGoal: "",
    intentDraft: null,
    error: "",
    importedFrom: "",
    skipToManifest: false,
  },
  states: {
    dataset: {
      on: {
        EDIT_DATASET: { actions: assign(({ event }) => ({ datasetPath: event.datasetPath, displayName: event.displayName })) },
        SESSION_CREATED: { target: "intent", actions: assign(({ event }) => ({ sessionId: event.sessionId, error: "" })) },
        IMPORT_SESSION_CREATED: [
          {
            target: "manifest",
            guard: ({ event }) => Boolean(event.skipToManifest),
            actions: assign(({ event }) => ({
              sessionId: event.sessionId,
              importedFrom: event.importedFrom || "",
              skipToManifest: true,
              error: "",
            })),
          },
          {
            target: "taskSpec",
            actions: assign(({ event }) => ({
              sessionId: event.sessionId,
              importedFrom: event.importedFrom || "",
              skipToManifest: false,
              error: "",
            })),
          },
        ],
        FAIL: { actions: assign(({ event }) => ({ error: event.error })) },
      },
    },
    intent: {
      on: {
        EDIT_GOAL: { actions: assign(({ event }) => ({ businessGoal: event.businessGoal })) },
        INTENT_READY: { target: "reviewIntent", actions: assign(({ event }) => ({ intentDraft: event.draft, error: "" })) },
        BACK: "dataset",
        FAIL: { actions: assign(({ event }) => ({ error: event.error })) },
      },
    },
    reviewIntent: {
      on: {
        CONFIRMED: "taskSpec",
        BACK: "intent",
        FAIL: { actions: assign(({ event }) => ({ error: event.error })) },
      },
    },
    taskSpec: {
      on: {
        SPEC_READY: "manifest",
        BACK: [
          {
            target: "dataset",
            guard: ({ context }) => Boolean(context.importedFrom),
          },
          { target: "reviewIntent" },
        ],
        FAIL: { actions: assign(({ event }) => ({ error: event.error })) },
      },
    },
    manifest: {
      on: {
        BACK: [
          {
            target: "dataset",
            guard: ({ context }) => Boolean(context.importedFrom || context.skipToManifest),
          },
          { target: "taskSpec" },
        ],
        FAIL: { actions: assign(({ event }) => ({ error: event.error })) },
      },
    },
    done: {
      on: {
        RESET: {
          target: "dataset",
          actions: assign(() => ({
            datasetPath: "",
            displayName: "",
            sessionId: "",
            businessGoal: "",
            intentDraft: null,
            error: "",
            importedFrom: "",
            skipToManifest: false,
          })),
        },
      },
    },
  },
});
// AI Generated End
