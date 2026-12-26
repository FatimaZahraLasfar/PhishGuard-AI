import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, NavLink, Route, Routes } from "react-router-dom";
import About from "./pages/About";
import Analyze from "./pages/Analyze";
import Dashboard from "./pages/Dashboard";
import History from "./pages/History";
import Home from "./pages/Home";
import "./assets/style.css";

const NAV = [["/", "Home"], ["/image", "Image"], ["/url", "URL"], ["/multimodal", "Multimodal"],
  ["/history", "History"], ["/statistics", "Statistics"], ["/about", "About"]];

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <BrowserRouter>
      <header><strong>🛡 PhishGuard AI</strong><nav>{NAV.map(([to, t]) => <NavLink key={to} to={to} end>{t}</NavLink>)}</nav></header>
      <main>
        <Routes>
          <Route path="/" element={<Home />} />
          {(["image", "url", "multimodal"] as const).map((m) => <Route key={m} path={`/${m}`} element={<Analyze key={m} mode={m} />} />)}
          <Route path="/history" element={<History />} />
          <Route path="/statistics" element={<Dashboard />} />
          <Route path="/about" element={<About />} />
          <Route path="*" element={<Home />} />
        </Routes>
      </main>
    </BrowserRouter>
  </StrictMode>,
);
