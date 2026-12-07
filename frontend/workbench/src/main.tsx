import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import WorkbenchApp from "./WorkbenchApp";
import "./workbench.css";
import "./light-workbench.css";

createRoot(document.getElementById("workbench-root")!).render(
  <StrictMode>
    <WorkbenchApp />
  </StrictMode>,
);
