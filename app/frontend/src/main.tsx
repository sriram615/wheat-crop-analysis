import { StrictMode, Suspense, lazy } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import "./index.css";
import { LangProvider } from "./lib/i18n";
import { AppShell } from "./components/AppShell";
import Check from "./pages/Check";
import Batch from "./pages/Batch";
// Charts load only when the dashboard is opened, so the farmer screen stays light.
const Research = lazy(() => import("./pages/Research"));
const About = lazy(() => import("./pages/About"));

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <LangProvider>
      <BrowserRouter>
        <Routes>
          <Route element={<AppShell />}>
            <Route index element={<Check />} />
            <Route path="batch" element={<Batch />} />
            <Route path="research" element={<Suspense fallback={null}><Research /></Suspense>} />
            <Route path="about" element={<Suspense fallback={null}><About /></Suspense>} />
            <Route path="*" element={<Check />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </LangProvider>
  </StrictMode>,
);
