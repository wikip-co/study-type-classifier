export const state = ({stage}) => ({
  "start": "Read batch entry",
  "no": "Reject invalid entry",
  "yes": "Accept entry",
  "work": "Evaluate signals",
  "check": "Select label and scope",
  "done": "Emit classification",
  "failed": "Check unsuccessful"
})[stage];
export const group = ({stage}) => stage === "done" ? "Complete" :
  ["no","failed"].includes(stage) ? "Other path" : "In progress";
export const colors = {"In progress":"blue","Other path":"orange",Complete:"teal"};
export const step = (action, from, to) => ({
  Fallback: "No specific signal",
  Gate: to.validRecord ? "validRecord" : "otherwise",
  Work: "proceed", Check: "check result",
  Finish: to.checked ? "pass" : "fail", Stop: "end",
})[action];
