export const base =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api";
export const account = () =>
  JSON.parse(localStorage.getItem("account") || "null");
export function money(n: number) {
  return n == null ? "To assess" : "₹" + n.toLocaleString("en-IN");
}
export async function api(
  path: string,
  body?: any,
  method = body ? "POST" : "GET",
  blob = false,
) {
  const res = await fetch(base + path, {
    method,
    headers: {
      ...(body instanceof FormData
        ? {}
        : { "Content-Type": "application/json" }),
      Authorization: "Bearer " + (account()?.token || ""),
    },
    body: body instanceof FormData ? body : JSON.stringify(body),
  });
  if (!res.ok) {
    const msg = (await res.json()).detail;
    if (res.status == 401 && account()) {
      localStorage.clear();
      location.href = "/login";
    }
    throw Object.assign(
      Error(typeof msg === "string" ? msg : "Check the fields and try again"),
      { status: res.status, seconds: Number(res.headers.get("Retry-After")) },
    );
  }
  return blob ? res.blob() : res.json();
}
export function save(blob: Blob, name: string) {
  let a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 5000);
}
