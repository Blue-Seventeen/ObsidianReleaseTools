import { setResult } from "../core/utils.js";

export function createResultPanel(node) {
  return {
    set(value) {
      setResult(node, value);
    },
  };
}
