import React, { useState, useEffect } from 'react';
import { Header } from './components/Header';
import { Sidebar } from './components/Sidebar';
import { FeedbackModal } from './components/FeedbackModal';

import { LandingPageView } from './pages/LandingPageView';
import { DashboardView } from './pages/DashboardView';
import { RevenueIntelligenceView } from './pages/RevenueIntelligenceView';
import { PilotValidationView } from './pages/PilotValidationView';
import { PilotControlCenterView } from './pages/PilotControlCenterView';
import { ActionCenterView } from './pages/ActionCenterView';
import { CustomerIntelligenceView } from './pages/CustomerIntelligenceView';
import { QueueIntelligenceView } from './pages/QueueIntelligenceView';
import { StoreLayoutTwinView } from './pages/StoreLayoutTwinView';
import { SalesProfitView } from './pages/SalesProfitView';
import { InventoryView } from './pages/InventoryView';
import { DemandForecastView } from './pages/DemandForecastView';
import { StaffOptimizationView } from './pages/StaffOptimizationView';
import { IoTHealthView } from './pages/IoTHealthView';
import { LossSafetyView } from './pages/LossSafetyView';
import { AIAssistantView } from './pages/AIAssistantView';
import { MultiStoreView } from './pages/MultiStoreView';
import { ReportsROIView } from './pages/ReportsROIView';
import { IntegrationsView } from './pages/IntegrationsView';
import { SystemHealthView } from './pages/SystemHealthView';
import { OnboardingWizardView } from './pages/OnboardingWizardView';
import { AdminSetupView } from './pages/AdminSetupView';

import { api } from './services/api';
import { DashboardKPIs, HourlyTrafficPoint, AIInsight, ActionItem } from './types';

export function App() {
  const [activeTab, setActiveTab] = useState<string>('dashboard');
  const [isDemoMode, setIsDemoMode] = useState<boolean>(true);

  const [kpis, setKpis] = useState<DashboardKPIs | null>(null);
  const [traffic, setTraffic] = useState<HourlyTrafficPoint[]>([]);
  const [insights, setInsights] = useState<AIInsight[]>([]);
  const [actions, setActions] = useState<ActionItem[]>([]);

  // Feedback Modal State
  const [feedbackItem, setFeedbackItem] = useState<ActionItem | null>(null);

  const loadData = () => {
    api.getDashboardKPIs().then(setKpis);
    api.getHourlyTraffic().then(setTraffic);
    api.getTopInsights().then(setInsights);
    api.getActionItems().then(setActions);
  };

  useEffect(() => {
    loadData();
    const interval = setInterval(loadData, 8000);
    return () => clearInterval(interval);
  }, []);

  const handleUpdateStatus = async (itemId: string, status: string) => {
    await api.updateActionItem(itemId, { status });
    loadData();
  };

  const handleRecordFeedback = async (payload: any) => {
    await api.recordActionOutcome(payload);
    setFeedbackItem(null);
    loadData();
  };

  const urgentActionsCount = actions.filter(a => a.status === 'open' && (a.severity === 'critical' || a.severity === 'high')).length;

  if (activeTab === 'landing') {
    return <LandingPageView onEnterApp={() => setActiveTab('dashboard')} />;
  }

  return (
    <div className="min-h-screen bg-[#070a12] text-slate-100 flex flex-col">
      <Header
        currentTab={activeTab}
        isDemoMode={isDemoMode}
        onToggleDemo={() => setIsDemoMode(!isDemoMode)}
        onOpenOnboarding={() => setActiveTab('onboarding')}
        openActionCenterCount={urgentActionsCount}
      />

      <div className="flex flex-1 overflow-hidden">
        <Sidebar
          activeTab={activeTab}
          setActiveTab={setActiveTab}
          urgentCount={urgentActionsCount}
        />

        <main className="flex-1 overflow-y-auto bg-[#070a12]">
          {activeTab === 'dashboard' && (
            <DashboardView
              kpis={kpis}
              hourlyTraffic={traffic}
              topInsights={insights}
              onNavigateToActionCenter={() => setActiveTab('action-center')}
              onNavigateToTwin={() => setActiveTab('digital-twin')}
            />
          )}

          {activeTab === 'revenue-intelligence' && <RevenueIntelligenceView />}
          {activeTab === 'pilot-control-center' && <PilotControlCenterView />}
          {activeTab === 'pilot-validation' && <PilotValidationView />}

          {activeTab === 'action-center' && (
            <ActionCenterView
              items={actions}
              onOpenFeedbackModal={item => setFeedbackItem(item)}
              onUpdateStatus={handleUpdateStatus}
            />
          )}

          {activeTab === 'customers' && <CustomerIntelligenceView />}
          {activeTab === 'queues' && <QueueIntelligenceView />}
          {activeTab === 'digital-twin' && <StoreLayoutTwinView />}
          {activeTab === 'sales' && <SalesProfitView />}
          {activeTab === 'inventory' && <InventoryView />}
          {activeTab === 'forecast' && <DemandForecastView />}
          {activeTab === 'staff' && <StaffOptimizationView />}
          {activeTab === 'iot' && <IoTHealthView />}
          {activeTab === 'safety' && <LossSafetyView />}
          {activeTab === 'ai-assistant' && <AIAssistantView />}
          {activeTab === 'multi-store' && <MultiStoreView />}
          {activeTab === 'reports' && <ReportsROIView />}
          {activeTab === 'integrations' && <IntegrationsView />}
          {activeTab === 'health' && <SystemHealthView />}
          {activeTab === 'admin-setup' && (
            <AdminSetupView onNavigateToPilot={() => setActiveTab('pilot-control-center')} />
          )}
          {activeTab === 'onboarding' && (
            <OnboardingWizardView
              onComplete={() => setActiveTab('pilot-control-center')}
              onNavigateToAdmin={() => setActiveTab('admin-setup')}
            />
          )}
        </main>
      </div>

      <FeedbackModal
        item={feedbackItem}
        onClose={() => setFeedbackItem(null)}
        onSubmit={handleRecordFeedback}
      />
    </div>
  );
}

export default App;