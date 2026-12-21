// What the user prepared on the start page (photo and text) while the session it belongs to is being created.
// ponytail: module memory, lost on a reload; the photo input is still open there.
type Draft = { photo?: File; text?: string };
let draft: Draft = {};
export const keepDraft = (d: Draft) => {
  draft = d;
};
export const readDraft = () => draft;
