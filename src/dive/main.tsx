import { createRoot } from "react-dom/client";
import "../index.css";
import { Dive } from "./Dive.tsx";

const root = document.getElementById("root");
if (root) createRoot(root).render(<Dive />);
