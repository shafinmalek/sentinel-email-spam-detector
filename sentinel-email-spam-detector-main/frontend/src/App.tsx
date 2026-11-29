import React, { useState, useEffect } from 'react';
import { Sidebar } from './components/Sidebar';
import type { NavTab } from './components/Sidebar';
import { Header } from './components/Header';
import { Overview } from './pages/Overview';
import { EmailAnalyzer } from './pages/EmailAnalyzer';
import { ModelAnalytics } from './pages/ModelAnalytics';
import { DatasetExplorer } from './pages/DatasetExplorer';
import { ModelSettings } from './pages/ModelSettings';
import { api } from './services/api';
import type { DatasetSummary, EvaluateResponse, ModelStatus } from './types';

export const App: React.FC = () => {
  const [activeTab, setActiveTab] = useState<NavTab>('overview');
  const [summary, setSummary] = useState<DatasetSummary | null>(null);
  const [evaluation, setEvaluation] = useState<EvaluateResponse | null>(null);
  const [status, setStatus] = useState<ModelStatus | null>(null);
  const [isBackendHealthy, setIsBackendHealthy] = useState(false);
  const [isLoading, setIsLoading] = useState(true);

  const fetchInitialData = async () => {
    setIsLoading(true);
    try {
      const health = await api.getHealth();
      setIsBackendHealthy(health.status === 'healthy');

      const [summaryRes, evalRes, statusRes] = await Promise.all([
        api.getDatasetSummary(),
        api.getEvaluation(),
        api.getModelStatus(),
      ]);

      setSummary(summaryRes);
      setEvaluation(evalRes);
      setStatus(statusRes);
    } catch (err) {
      console.error('Failed to connect to SENTINEL backend:', err);
      setIsBackendHealthy(false);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchInitialData();
  }, []);

  const handleDatasetUpdated = (newSummary: DatasetSummary) => {
    setSummary(newSummary);
    // Refresh evaluation and status after dataset update
    Promise.all([api.getEvaluation(), api.getModelStatus()]).then(([evalRes, statusRes]) => {
      setEvaluation(evalRes);
      setStatus(statusRes);
    });
  };

  const handleModelRetrained = (newEvaluation: EvaluateResponse) => {
    setEvaluation(newEvaluation);
    api.getModelStatus().then(setStatus);
  };

  const pageHeaders: Record<NavTab, { title: string; subtitle: string }> = {
    overview: {
      title: 'Platform Overview & Telemetry',
      subtitle: 'Real-time performance indicators, active corpus density, and classification pipeline status.',
    },
    analyzer: {
      title: 'Inbound Email Threat Inspection',
      subtitle: 'Payload vector evaluation, Bayesian likelihood estimation, and token attribution.',
    },
    analytics: {
      title: 'Model Validation & Error Analysis',
      subtitle: 'Held-out test split metrics, confusion matrix trade-offs, and classification reports.',
    },
    explorer: {
      title: 'Threat Intelligence Corpus Repository',
      subtitle: 'Searchable database of labeled training payloads with custom CSV import capabilities.',
    },
    settings: {
      title: 'Pipeline Hyperparameters & Retraining',
      subtitle: 'Fine-tune feature vectorization length, Laplace alpha, and training splits.',
    },
  };

  return (
    <div className="flex min-h-screen bg-[#0b0f19] text-[#f8fafc]">
      {/* Sidebar Navigation */}
      <Sidebar
        activeTab={activeTab}
        onTabChange={setActiveTab}
        corpusSource={summary?.source}
        isBackendHealthy={isBackendHealthy}
      />

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0">
        <Header
          title={pageHeaders[activeTab].title}
          subtitle={pageHeaders[activeTab].subtitle}
          modelFitted={status?.model_fitted ?? false}
        />

        <main className="flex-1 p-8 overflow-y-auto">
          {activeTab === 'overview' && (
            <Overview
              summary={summary}
              evaluation={evaluation}
              status={status}
              onNavigate={setActiveTab}
              isLoading={isLoading}
            />
          )}

          {activeTab === 'analyzer' && <EmailAnalyzer />}

          {activeTab === 'analytics' && (
            <ModelAnalytics
              evaluation={evaluation}
              isLoading={isLoading}
            />
          )}

          {activeTab === 'explorer' && (
            <DatasetExplorer
              summary={summary}
              onDatasetUpdated={handleDatasetUpdated}
            />
          )}

          {activeTab === 'settings' && (
            <ModelSettings
              status={status}
              onModelRetrained={handleModelRetrained}
            />
          )}
        </main>
      </div>
    </div>
  );
};

export default App;
