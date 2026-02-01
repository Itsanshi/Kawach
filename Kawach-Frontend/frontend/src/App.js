import React, { useState, useEffect } from "react";
import "@/App.css";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import { TopNav } from "./components/TopNav";
import { Sidebar } from "./components/Sidebar";
import { LoadingScreen } from "./components/LoadingScreen";
import { Dashboard } from "./pages/Dashboard";
import { LiveTraffic } from "./pages/LiveTraffic";
import { Anomalies } from "./pages/Anomalies";
import { AnomalyDetail } from "./pages/AnomalyDetail";
import { Recommendations } from "./pages/Recommendations";
import { Reports } from "./pages/Reports";
import { ModelsBaselines } from "./pages/ModelsBaselines";
import { SystemHealth } from "./pages/SystemHealth";
import { Settings } from "./pages/Settings";
import { NetworkMapAdvanced } from "./pages/NetworkMapAdvanced";
import { GlobalIntelligence } from "./pages/GlobalIntelligence";
import { ThreatPrediction } from "./pages/ThreatPrediction";
import { AICapabilities } from "./pages/AICapabilities";
import { Toaster } from "./components/ui/sonner";

function App() {
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    // Show loading screen on first visit
    const hasVisited = sessionStorage.getItem('kawach-visited');
    if (hasVisited) {
      setIsLoading(false);
    }
  }, []);

  const handleLoadingComplete = () => {
    sessionStorage.setItem('kawach-visited', 'true');
    setIsLoading(false);
  };

  if (isLoading) {
    return <LoadingScreen onComplete={handleLoadingComplete} />;
  }

  return (
    <div className="App min-h-screen bg-background">
      <BrowserRouter>
        <TopNav systemStatus="live" threatLevel="low" alertCount={3} />
        <div className="flex">
          <Sidebar />
          <main className="flex-1 overflow-auto">
            <Routes>
              <Route path="/" element={<Dashboard />} />
              <Route path="/live-traffic" element={<LiveTraffic />} />
              <Route path="/network-map" element={<NetworkMapAdvanced />} />
              <Route path="/timeline" element={<Anomalies />} />
              <Route path="/anomaly/:id" element={<AnomalyDetail />} />
              <Route path="/recommendations" element={<Recommendations />} />
              <Route path="/models" element={<ModelsBaselines />} />
              <Route path="/reports" element={<Reports />} />
              <Route path="/system-health" element={<SystemHealth />} />
              <Route path="/global-intelligence" element={<GlobalIntelligence />} />
              <Route path="/threat-prediction" element={<ThreatPrediction />} />
              <Route path="/ai-capabilities" element={<AICapabilities />} />
              <Route path="/settings" element={<Settings />} />
            </Routes>
          </main>
        </div>
        <Toaster />
      </BrowserRouter>
    </div>
  );
}

export default App;