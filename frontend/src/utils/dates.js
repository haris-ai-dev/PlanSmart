export const toISO = (d) => {
  const x = new Date(d);
  return new Date(x.getTime() - x.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
};
export const addDays = (d, n) => {
  const x = new Date(d);
  x.setDate(x.getDate() + n);
  return x;
};
export const todayISO = () => toISO(new Date());
export const daysUntil = (iso) =>
  Math.ceil((new Date(iso + "T00:00:00") - new Date(new Date().toDateString())) / 86400000);
export const formatDate = (iso, opts = { day: "numeric", month: "short", year: "numeric" }) =>
  new Date(iso + "T00:00:00").toLocaleDateString("en-GB", opts);
