/// <reference path="../pb_data/types.d.ts" />
// ZabanTo schema. Requires PocketBase 0.30+.
//
// Public content (languages, units, lessons, stories, exams) is readable by everyone.
// Personal data (progress, activity, wallet, purchases) is readable only by its owner.
// Every write to money, codes, or subscriptions goes through the FastAPI server,
// which uses a superuser token. Clients never write those collections directly.

const LANGS = ["de", "en", "tr", "fr", "es", "ru", "ar"];
const LEVELS = ["A1", "A2", "B1", "B2", "C1", "C2"];
const OWN = (field) => `${field} = @request.auth.id`;

migrate((app) => {
  const users = app.findCollectionByNameOrId("users");

  // --- extra fields on the built-in users collection ---
  users.fields.add(new TextField({ name: "phone", max: 20 }));
  users.fields.add(new TextField({ name: "ref_code", max: 12 }));
  users.fields.add(new RelationField({ name: "referred_by", collectionId: users.id, maxSelect: 1 }));
  users.fields.add(new BoolField({ name: "referral_paid" }));
  users.fields.add(new NumberField({ name: "referral_pending", min: 0, onlyInt: true }));
  users.fields.add(new DateField({ name: "pro_until" }));
  users.fields.add(new SelectField({ name: "plan", values: ["m", "y"], maxSelect: 1 }));
  users.fields.add(new SelectField({ name: "role", values: ["user", "admin"], maxSelect: 1 }));
  users.indexes = ["CREATE UNIQUE INDEX idx_users_ref_code ON users (ref_code) WHERE ref_code != ''"];
  app.save(users);

  const languages = new Collection({
    type: "base", name: "languages", listRule: "", viewRule: "",
    fields: [
      { name: "code", type: "select", required: true, maxSelect: 1, values: LANGS },
      { name: "name", type: "text", required: true, max: 60 },
      { name: "word_count", type: "number", onlyInt: true, min: 0 },
      { name: "course_key", type: "text", max: 40 },
    ],
    indexes: ["CREATE UNIQUE INDEX idx_languages_code ON languages (code)"],
  });
  app.save(languages);

  const units = new Collection({
    type: "base", name: "units", listRule: "", viewRule: "",
    fields: [
      { name: "language", type: "relation", required: true, maxSelect: 1, collectionId: languages.id, cascadeDelete: true },
      { name: "level", type: "select", required: true, maxSelect: 1, values: LEVELS },
      { name: "title", type: "text", required: true, max: 200 },
      { name: "position", type: "number", onlyInt: true, min: 0 },
      { name: "lesson_count", type: "number", onlyInt: true, min: 0 },
    ],
    indexes: ["CREATE INDEX idx_units_language ON units (language, position)"],
  });
  app.save(units);

  const lessons = new Collection({
    type: "base", name: "lessons", listRule: "", viewRule: "",
    fields: [
      { name: "language", type: "relation", required: true, maxSelect: 1, collectionId: languages.id, cascadeDelete: true },
      { name: "unit", type: "relation", maxSelect: 1, collectionId: units.id, cascadeDelete: false },
      // 0-based position in the course. Exercise banks are keyed by this number.
      { name: "position", type: "number", onlyInt: true, min: 0 },
      { name: "level", type: "select", required: true, maxSelect: 1, values: LEVELS },
      { name: "title", type: "text", required: true, max: 200 },
      { name: "title_fa", type: "text", max: 200 },
      // { w: [[word, meaning]...], x: [[phrase, meaning]...], g: [[question, meaning, options]...] }
      // Only some lessons have a body in the source data; the rest are empty.
      { name: "body", type: "json", maxSize: 2000000 },
    ],
    indexes: ["CREATE UNIQUE INDEX idx_lessons_lang_pos ON lessons (language, position)"],
  });
  app.save(lessons);

  // Practice material keyed by lesson position ("22", or "24.1" for a sub-lesson).
  // kind: gp = grammar practice, ex = examples, wd = word list, nw = new words, M = notes, ti = English title.
  const banks = new Collection({
    type: "base", name: "exercise_banks", listRule: "", viewRule: "",
    fields: [
      { name: "language", type: "relation", required: true, maxSelect: 1, collectionId: languages.id, cascadeDelete: true },
      { name: "key", type: "text", required: true, max: 20 },
      { name: "kind", type: "select", required: true, maxSelect: 1, values: ["gp", "ex", "wd", "nw", "M", "ti"] },
      { name: "data", type: "json", maxSize: 2000000 },
    ],
    indexes: ["CREATE INDEX idx_banks_lang_key ON exercise_banks (language, key)"],
  });
  app.save(banks);

  const stories = new Collection({
    type: "base", name: "stories", listRule: "", viewRule: "",
    fields: [
      { name: "language", type: "relation", required: true, maxSelect: 1, collectionId: languages.id, cascadeDelete: true },
      { name: "position", type: "number", onlyInt: true, min: 0 },
      { name: "level", type: "select", required: true, maxSelect: 1, values: LEVELS },
      { name: "title", type: "text", required: true, max: 200 },
      { name: "title_fa", type: "text", max: 200 },
      // [[target_sentence, persian_sentence], ...]; null when the source has no text
      { name: "sentences", type: "json", maxSize: 500000 },
    ],
  });
  app.save(stories);

  const podcasts = new Collection({
    type: "base", name: "podcasts", listRule: "", viewRule: "",
    fields: [
      { name: "language", type: "relation", required: true, maxSelect: 1, collectionId: languages.id, cascadeDelete: true },
      { name: "episode", type: "text", required: true, max: 40 },
      { name: "level", type: "select", required: true, maxSelect: 1, values: LEVELS },
      { name: "title", type: "text", required: true, max: 200 },
      { name: "title_fa", type: "text", max: 200 },
      { name: "data", type: "json", maxSize: 2000000 },
    ],
  });
  app.save(podcasts);

  const examSets = new Collection({
    type: "base", name: "exam_sets", listRule: "", viewRule: "",
    fields: [
      { name: "language", type: "relation", required: true, maxSelect: 1, collectionId: languages.id, cascadeDelete: true },
      { name: "exam", type: "select", required: true, maxSelect: 1, values: ["torfl", "cam"] },
      { name: "level", type: "select", required: true, maxSelect: 1, values: LEVELS },
      { name: "name", type: "text", required: true, max: 200 },
      // minutes per section: { L, H, S, P }
      { name: "minutes", type: "json", maxSize: 2000 },
      // { L: [...], H: [...], S: [...], P: [...] } exactly as in the source
      { name: "sections", type: "json", maxSize: 2000000 },
    ],
  });
  app.save(examSets);

  // --- personal data ---
  const progress = new Collection({
    type: "base", name: "progress",
    listRule: OWN("user"), viewRule: OWN("user"), createRule: null, updateRule: null, deleteRule: null,
    fields: [
      { name: "user", type: "relation", required: true, maxSelect: 1, collectionId: users.id, cascadeDelete: true },
      { name: "lesson", type: "relation", required: true, maxSelect: 1, collectionId: lessons.id, cascadeDelete: true },
      { name: "done", type: "bool" },
      { name: "score", type: "number", onlyInt: true, min: 0, max: 100 },
    ],
    indexes: ["CREATE UNIQUE INDEX idx_progress_user_lesson ON progress (user, lesson)"],
  });
  app.save(progress);

  const activity = new Collection({
    type: "base", name: "activity",
    listRule: OWN("user"), viewRule: OWN("user"), createRule: null, updateRule: null, deleteRule: null,
    fields: [
      { name: "user", type: "relation", required: true, maxSelect: 1, collectionId: users.id, cascadeDelete: true },
      // Calendar day in Asia/Tehran, YYYY-MM-DD
      { name: "day", type: "text", required: true, max: 10 },
      { name: "points", type: "number", onlyInt: true, min: 0 },
    ],
    indexes: ["CREATE UNIQUE INDEX idx_activity_user_day ON activity (user, day)"],
  });
  app.save(activity);

  const wallet = new Collection({
    type: "base", name: "wallet_entries",
    listRule: OWN("user"), viewRule: OWN("user"), createRule: null, updateRule: null, deleteRule: null,
    fields: [
      { name: "user", type: "relation", required: true, maxSelect: 1, collectionId: users.id, cascadeDelete: true },
      { name: "amount", type: "number", required: true, onlyInt: true },
      { name: "reason", type: "text", required: true, max: 200 },
      { name: "created", type: "autodate", onCreate: true, onUpdate: false },
    ],
    indexes: ["CREATE INDEX idx_wallet_user ON wallet_entries (user)"],
  });
  app.save(wallet);

  const codes = new Collection({
    type: "base", name: "charge_codes",
    listRule: null, viewRule: null, createRule: null, updateRule: null, deleteRule: null,
    fields: [
      { name: "code", type: "text", required: true, max: 20 },
      { name: "amount", type: "number", required: true, onlyInt: true, min: 1000 },
      { name: "note", type: "text", max: 100 },
      { name: "used_by", type: "relation", maxSelect: 1, collectionId: users.id, cascadeDelete: false },
      { name: "used_at", type: "date" },
    ],
    indexes: ["CREATE UNIQUE INDEX idx_codes_code ON charge_codes (code)"],
  });
  app.save(codes);

  const purchases = new Collection({
    type: "base", name: "purchases",
    listRule: null, viewRule: null, createRule: null, updateRule: null, deleteRule: null,
    fields: [
      { name: "user", type: "relation", required: true, maxSelect: 1, collectionId: users.id, cascadeDelete: false },
      { name: "to_user", type: "relation", maxSelect: 1, collectionId: users.id, cascadeDelete: false },
      { name: "plan", type: "select", required: true, maxSelect: 1, values: ["m", "y"] },
      { name: "days", type: "number", required: true, onlyInt: true, min: 1 },
      { name: "amount", type: "number", required: true, onlyInt: true, min: 0 },
      { name: "via", type: "select", required: true, maxSelect: 1, values: ["wallet", "card", "admin"] },
      { name: "discount", type: "number", onlyInt: true, min: 0, max: 100 },
      { name: "created", type: "autodate", onCreate: true, onUpdate: false },
    ],
  });
  app.save(purchases);

  const cardRequests = new Collection({
    type: "base", name: "card_requests",
    listRule: null, viewRule: null, createRule: null, updateRule: null, deleteRule: null,
    fields: [
      { name: "user", type: "relation", required: true, maxSelect: 1, collectionId: users.id, cascadeDelete: true },
      { name: "plan", type: "select", required: true, maxSelect: 1, values: ["m", "y"] },
      { name: "amount", type: "number", required: true, onlyInt: true, min: 0 },
      { name: "status", type: "select", required: true, maxSelect: 1, values: ["pending", "approved", "rejected"] },
      { name: "created", type: "autodate", onCreate: true, onUpdate: false },
    ],
  });
  app.save(cardRequests);

  const coupons = new Collection({
    type: "base", name: "coupons",
    listRule: OWN("user"), viewRule: OWN("user"), createRule: null, updateRule: null, deleteRule: null,
    fields: [
      { name: "user", type: "relation", required: true, maxSelect: 1, collectionId: users.id, cascadeDelete: true },
      { name: "percent", type: "number", required: true, onlyInt: true, min: 1, max: 100 },
      { name: "used", type: "bool" },
      { name: "expires", type: "date", required: true },
    ],
  });
  app.save(coupons);

  const spins = new Collection({
    type: "base", name: "spins",
    listRule: OWN("user"), viewRule: OWN("user"), createRule: null, updateRule: null, deleteRule: null,
    fields: [
      { name: "user", type: "relation", required: true, maxSelect: 1, collectionId: users.id, cascadeDelete: true },
      { name: "slot", type: "text", required: true, max: 60 },
      { name: "percent", type: "number", onlyInt: true, min: 0, max: 100 },
      { name: "created", type: "autodate", onCreate: true, onUpdate: false },
    ],
  });
  app.save(spins);
}, (app) => {
  for (const name of ["spins", "coupons", "card_requests", "purchases", "charge_codes", "wallet_entries",
    "activity", "progress", "exam_sets", "podcasts", "stories", "exercise_banks", "lessons", "units", "languages"]) {
    try { app.delete(app.findCollectionByNameOrId(name)); } catch (_) {}
  }
  const users = app.findCollectionByNameOrId("users");
  for (const f of ["phone", "ref_code", "referred_by", "referral_paid", "referral_pending", "pro_until", "plan", "role"]) {
    users.fields.removeByName(f);
  }
  app.save(users);
});
