import { safeNext } from "@/lib/safe-next";

const home = "https://ama.vn";
test("after signing in we only go to a page of this site", () => {
  expect(safeNext("/sessions/1?a=b", home)).toBe(`${home}/sessions/1?a=b`);
  for (const next of [null, "", "//evil.example", "/\\evil.example", "/\t/evil.example", "https://evil.example", "javascript:alert(1)", "/login", "http://["]) {
    expect(new URL(safeNext(next, home)).href).toBe(`${home}/`);
  }
  expect(new URL(safeNext("/x/..//evil.example", home)).origin).toBe(home);
});
