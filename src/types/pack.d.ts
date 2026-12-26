declare module "virtual:pack" {
  const list: import("../core/pack.ts").PackList | null;
  export default list;
}
