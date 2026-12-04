import { useEffect } from "react";
import { Route, Routes, useLocation } from "react-router-dom";
import Layout from "./components/Layout";
import Home from "./pages/Home";
import Install from "./pages/Install";
import QuickStart from "./pages/QuickStart";
import Lighting from "./pages/Lighting";
import Effects from "./pages/Effects";
import UI from "./pages/UI";
import Animation from "./pages/Animation";
import Parallax from "./pages/Parallax";
import Transitions from "./pages/Transitions";
import Audio from "./pages/Audio";
import Inventory from "./pages/Inventory";
import Core from "./pages/Core";
import Debug from "./pages/Debug";
import Examples from "./pages/Examples";
import Playground from "./pages/Playground";
import ApiIndex from "./pages/ApiIndex";

function ScrollManager() {
  const { pathname, hash } = useLocation();
  useEffect(() => {
    if (hash) {
      const target = document.getElementById(hash.slice(1));
      if (target) {
        target.scrollIntoView({ behavior: "smooth" });
        return;
      }
    }
    window.scrollTo({ top: 0 });
  }, [pathname, hash]);
  return null;
}

export function PageRoutes() {
  return (
    <Routes>
      <Route path="/" element={<Home />} />
      <Route path="/install" element={<Install />} />
      <Route path="/quick-start" element={<QuickStart />} />
      <Route path="/lighting" element={<Lighting />} />
      <Route path="/effects" element={<Effects />} />
      <Route path="/ui" element={<UI />} />
      <Route path="/animation" element={<Animation />} />
      <Route path="/parallax" element={<Parallax />} />
      <Route path="/transitions" element={<Transitions />} />
      <Route path="/audio" element={<Audio />} />
      <Route path="/inventory" element={<Inventory />} />
      <Route path="/core" element={<Core />} />
      <Route path="/debug" element={<Debug />} />
      <Route path="/examples" element={<Examples />} />
      <Route path="/playground" element={<Playground />} />
      <Route path="/api" element={<ApiIndex />} />
      <Route path="*" element={<Home />} />
    </Routes>
  );
}

export default function App() {
  return (
    <Layout>
      <ScrollManager />
      <PageRoutes />
    </Layout>
  );
}
