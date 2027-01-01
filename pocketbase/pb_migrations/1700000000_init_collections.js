/// <reference path="../pb_data/types.d.ts" />
// Core collections for ZabanTo. Requires PocketBase 0.23+.
// `users` is PocketBase's built-in auth collection and is not created here.

migrate((app) => {
  const topics = new Collection({
    type: "base",
    name: "topics",
    listRule: "",
    viewRule: "",
    fields: [
      { name: "lang", type: "select", required: true, maxSelect: 1,
        values: ["de", "en", "tr", "fr", "es", "ru", "ar"] },
      { name: "level", type: "select", required: true, maxSelect: 1,
        values: ["A1", "A2", "B1", "B2", "C1", "C2"] },
      { name: "title", type: "text", required: true, max: 200 },
      // Not "required": PocketBase treats 0 as blank, and position 0 is the first lesson.
      { name: "position", type: "number", onlyInt: true, min: 0 },
      { name: "created", type: "autodate", onCreate: true, onUpdate: false },
      { name: "updated", type: "autodate", onCreate: true, onUpdate: true },
    ],
    indexes: ["CREATE INDEX idx_topics_lang ON topics (lang, position)"],
  });
  app.save(topics);

  const progress = new Collection({
    type: "base",
    name: "progress",
    // Users can read their own rows. Writes go through the API (admin token).
    listRule: "user = @request.auth.id",
    viewRule: "user = @request.auth.id",
    createRule: null,
    updateRule: null,
    deleteRule: null,
    fields: [
      { name: "user", type: "relation", required: true, maxSelect: 1,
        collectionId: app.findCollectionByNameOrId("users").id, cascadeDelete: true },
      { name: "topic", type: "relation", required: true, maxSelect: 1,
        collectionId: topics.id, cascadeDelete: true },
      { name: "done", type: "bool" },
      { name: "score", type: "number", onlyInt: true, min: 0, max: 100 },
      { name: "created", type: "autodate", onCreate: true, onUpdate: false },
      { name: "updated", type: "autodate", onCreate: true, onUpdate: true },
    ],
    indexes: ["CREATE UNIQUE INDEX idx_progress_user_topic ON progress (user, topic)"],
  });
  app.save(progress);

  const wallet = new Collection({
    type: "base",
    name: "wallet_entries",
    // Ledger rows are private to the server. Nobody reads them directly.
    listRule: null,
    viewRule: null,
    createRule: null,
    updateRule: null,
    deleteRule: null,
    fields: [
      { name: "user", type: "relation", required: true, maxSelect: 1,
        collectionId: app.findCollectionByNameOrId("users").id, cascadeDelete: true },
      { name: "amount", type: "number", required: true, onlyInt: true },
      { name: "reason", type: "text", required: true, max: 200 },
      { name: "created", type: "autodate", onCreate: true, onUpdate: false },
    ],
    indexes: ["CREATE INDEX idx_wallet_user ON wallet_entries (user)"],
  });
  app.save(wallet);
}, (app) => {
  for (const name of ["wallet_entries", "progress", "topics"]) {
    try {
      app.delete(app.findCollectionByNameOrId(name));
    } catch (_) {}
  }
});
