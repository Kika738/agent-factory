export function postToVsCode(message) {
  const acquireApi = globalThis.acquireVsCodeApi;
  if (typeof acquireApi === "function") {
    acquireApi().postMessage(message);
  }
}
