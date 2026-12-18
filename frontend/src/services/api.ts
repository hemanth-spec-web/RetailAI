const API_BASE_URL = 'http://localhost:8000/api/v1';

let cachedToken: string | null = localStorage.getItem('retail_ai_token');

export const authManager = {
  getToken: () => cachedToken,
  setToken: (token: string) => {
    cachedToken = token;
    localStorage.setItem('retail_ai_token', token);
  },
  clearToken: () => {
    cachedToken = null;
    localStorage.removeItem('retail_ai_token');
  },
  ensureToken: async (): Promise<string | null> => {
    if (cachedToken) return cachedToken;
    try {
      const res = await fetch(`${API_BASE_URL}/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: 'manager@abcretail.com', password: 'Manager@1234' })
      });
      if (res.ok) {
        const data = await res.json();
        if (data.access_token) {
          authManager.setToken(data.access_token);
          return data.access_token;
        }
      }
    } catch {
      // Fallback
    }
    return null;
  }
};

async function authFetch(url: string, options: RequestInit = {}): Promise<Response> {
  let token = authManager.getToken();
  if (!token) {
    token = await authManager.ensureToken();
  }

  const headers = new Headers(options.headers || {});
  if (token && !headers.has('Authorization')) {
    headers.set('Authorization', `Bearer ${token}`);
  }

  const response = await fetch(url, { ...options, headers });

  // If 401, clear cache and retry once
  if (response.status === 401) {
    authManager.clearToken();
    const freshToken = await authManager.ensureToken();
    if (freshToken) {
      headers.set('Authorization', `Bearer ${freshToken}`);
      return fetch(url, { ...options, headers });
    }
  }

  return response;
}

export const api = {
  login: async (email: string, password: string) => {
    const res = await fetch(`${API_BASE_URL}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password })
    });
    if (res.ok) {
      const data = await res.json();
      if (data.access_token) {
        authManager.setToken(data.access_token);
      }
      return data;
    }
    throw new Error('Login failed');
  },
  getDashboardKPIs: async (storeId?: string) => {
    try {
      const url = storeId ? `${API_BASE_URL}/dashboard/kpis?store_id=${storeId}` : `${API_BASE_URL}/dashboard/kpis`;
      const res = await authFetch(url);
      return await res.json();
    } catch {
      return null;
    }
  },
  getHourlyTraffic: async (storeId?: string) => {
    try {
      const url = storeId ? `${API_BASE_URL}/dashboard/hourly-traffic?store_id=${storeId}` : `${API_BASE_URL}/dashboard/hourly-traffic`;
      const res = await authFetch(url);
      return await res.json();
    } catch {
      return [];
    }
  },
  getTopInsights: async (storeId?: string) => {
    try {
      const url = storeId ? `${API_BASE_URL}/dashboard/top-insights?store_id=${storeId}` : `${API_BASE_URL}/dashboard/top-insights`;
      const res = await authFetch(url);
      return await res.json();
    } catch {
      return [];
    }
  },
  getActionItems: async (status?: string) => {
    try {
      const url = status ? `${API_BASE_URL}/action-center/items?status_filter=${status}` : `${API_BASE_URL}/action-center/items`;
      const res = await authFetch(url);
      return await res.json();
    } catch {
      return [];
    }
  },
  createActionItem: async (payload: { title: string; description?: string; severity?: string; assigned_to?: string; deadline?: string; store_id?: string }) => {
    const res = await authFetch(`${API_BASE_URL}/action-center/items`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    return await res.json();
  },
  updateActionItem: async (id: string, payload: any) => {
    const res = await authFetch(`${API_BASE_URL}/action-center/items/${id}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    return await res.json();
  },
  recordActionOutcome: async (payload: any) => {
    const res = await authFetch(`${API_BASE_URL}/action-center/outcomes`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    return await res.json();
  },
  getVisitorSummary: async () => {
    const res = await authFetch(`${API_BASE_URL}/analytics/visitors/summary`);
    return await res.json();
  },
  getZoneTraffic: async () => {
    const res = await authFetch(`${API_BASE_URL}/analytics/zones/traffic`);
    return await res.json();
  },
  getCustomerJourneys: async () => {
    const res = await authFetch(`${API_BASE_URL}/analytics/customer-journeys`);
    return await res.json();
  },
  getQueueStatus: async () => {
    const res = await authFetch(`${API_BASE_URL}/analytics/queues/status`);
    return await res.json();
  },
  getInventoryItems: async () => {
    const res = await authFetch(`${API_BASE_URL}/inventory/items`);
    return await res.json();
  },
  getExpiryAlerts: async () => {
    const res = await authFetch(`${API_BASE_URL}/inventory/expiry-alerts`);
    return await res.json();
  },
  getSalesSummary: async () => {
    const res = await authFetch(`${API_BASE_URL}/sales/summary`);
    return await res.json();
  },
  getCategoryPerformance: async () => {
    const res = await authFetch(`${API_BASE_URL}/sales/category-performance`);
    return await res.json();
  },
  getMarginQuadrants: async () => {
    const res = await authFetch(`${API_BASE_URL}/sales/margin-quadrants`);
    return await res.json();
  },
  getDemandForecast: async (product = 'Fresh Whole Milk 1L') => {
    const res = await authFetch(`${API_BASE_URL}/forecasting/demand-curve?product_name=${encodeURIComponent(product)}`);
    return await res.json();
  },
  getStaffRecommendations: async () => {
    const res = await authFetch(`${API_BASE_URL}/staff/recommendations`);
    return await res.json();
  },
  getSensorReadings: async () => {
    const res = await authFetch(`${API_BASE_URL}/iot/readings`);
    return await res.json();
  },
  getEquipmentHealth: async () => {
    const res = await authFetch(`${API_BASE_URL}/iot/equipment-health`);
    return await res.json();
  },
  getSafetyEvents: async () => {
    const res = await authFetch(`${API_BASE_URL}/safety/events`);
    return await res.json();
  },
  queryAIAssistant: async (question: string) => {
    const res = await authFetch(`${API_BASE_URL}/ai-assistant/query`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question })
    });
    return await res.json();
  },
  sendAIChatMessage: async (message: string, conversationId?: string, storeId?: string) => {
    const url = storeId ? `${API_BASE_URL}/ai-chat/message?store_id=${storeId}` : `${API_BASE_URL}/ai-chat/message`;
    const res = await authFetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message, conversation_id: conversationId })
    });
    return await res.json();
  },
  getAIConversations: async (storeId?: string) => {
    const url = storeId ? `${API_BASE_URL}/ai-chat/conversations?store_id=${storeId}` : `${API_BASE_URL}/ai-chat/conversations`;
    const res = await authFetch(url);
    return await res.json();
  },
  getAIConversationDetail: async (conversationId: string) => {
    const res = await authFetch(`${API_BASE_URL}/ai-chat/conversations/${conversationId}`);
    return await res.json();
  },
  deleteAIConversation: async (conversationId: string) => {
    const res = await authFetch(`${API_BASE_URL}/ai-chat/conversations/${conversationId}`, {
      method: 'DELETE'
    });
    return await res.json();
  },
  getStores: async () => {
    const res = await authFetch(`${API_BASE_URL}/stores`);
    return await res.json();
  },
  getStoreLayout: async (storeId = 'store-01') => {
    const res = await authFetch(`${API_BASE_URL}/stores/${storeId}/layout`);
    return await res.json();
  },
  simulateWhatIf: async (payload: { source_zone: string; target_zone: string; item_category: string }) => {
    const res = await authFetch(`${API_BASE_URL}/stores/what-if-simulation`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    return await res.json();
  },
  getMultiStoreComparison: async () => {
    const res = await authFetch(`${API_BASE_URL}/organizations/chain-comparison`);
    return await res.json();
  },
  getSystemHealth: async () => {
    const res = await fetch(`${API_BASE_URL}/health/system-status`);
    return await res.json();
  },
  getROISummary: async () => {
    const res = await authFetch(`${API_BASE_URL}/health/roi-summary`);
    return await res.json();
  },
  getDailyReport: async () => {
    const res = await authFetch(`${API_BASE_URL}/reports/daily-summary`);
    return await res.json();
  },
  getCameras: async (storeId?: string) => {
    const url = storeId ? `${API_BASE_URL}/cameras?store_id=${storeId}` : `${API_BASE_URL}/cameras`;
    const res = await authFetch(url);
    return await res.json();
  },
  getCameraById: async (cameraId: string) => {
    const res = await authFetch(`${API_BASE_URL}/cameras/${cameraId}`);
    return await res.json();
  },
  startCamera: async (cameraId: string, payload?: any) => {
    const res = await authFetch(`${API_BASE_URL}/cameras/${cameraId}/start`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload || {})
    });
    return await res.json();
  },
  stopCamera: async (cameraId: string) => {
    const res = await authFetch(`${API_BASE_URL}/cameras/${cameraId}/stop`, {
      method: 'POST'
    });
    return await res.json();
  },
  createCamera: async (payload: any) => {
    const res = await authFetch(`${API_BASE_URL}/cameras`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    return await res.json();
  },
  updateCamera: async (cameraId: string, payload: any) => {
    const res = await authFetch(`${API_BASE_URL}/cameras/${cameraId}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    return await res.json();
  },
  deleteCamera: async (cameraId: string) => {
    const res = await authFetch(`${API_BASE_URL}/cameras/${cameraId}`, {
      method: 'DELETE'
    });
    return await res.json();
  },
  testCamera: async (payload: any) => {
    const res = await authFetch(`${API_BASE_URL}/cameras/test`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    return await res.json();
  },
  testCameraById: async (cameraId: string) => {
    const res = await authFetch(`${API_BASE_URL}/cameras/${cameraId}/test`, {
      method: 'POST'
    });
    return await res.json();
  },
  getCameraStatus: async (cameraId: string) => {
    const res = await authFetch(`${API_BASE_URL}/cameras/${cameraId}/status`);
    return await res.json();
  },
  getCameraTelemetry: async (cameraId: string) => {
    const res = await authFetch(`${API_BASE_URL}/cameras/${cameraId}/telemetry`);
    return await res.json();
  },
  getIntegrations: async () => {
    const res = await authFetch(`${API_BASE_URL}/integrations`);
    return await res.json();
  },

  // Revenue Intelligence & ROI
  getOpportunities: async (storeId?: string, severity?: string, oppType?: string) => {
    const params = new URLSearchParams();
    if (storeId) params.append('store_id', storeId);
    if (severity) params.append('severity', severity);
    if (oppType) params.append('opp_type', oppType);
    const qs = params.toString() ? `?${params.toString()}` : '';
    const res = await authFetch(`${API_BASE_URL}/intelligence/opportunities${qs}`);
    return await res.json();
  },
  getOpportunityById: async (oppId: string, storeId?: string) => {
    const qs = storeId ? `?store_id=${storeId}` : '';
    const res = await authFetch(`${API_BASE_URL}/intelligence/opportunities/${oppId}${qs}`);
    return await res.json();
  },
  getIntelligenceSummary: async (storeId?: string) => {
    const qs = storeId ? `?store_id=${storeId}` : '';
    const res = await authFetch(`${API_BASE_URL}/intelligence/summary${qs}`);
    return await res.json();
  },
  getRevenueAtRisk: async (storeId?: string) => {
    const qs = storeId ? `?store_id=${storeId}` : '';
    const res = await authFetch(`${API_BASE_URL}/intelligence/revenue-at-risk${qs}`);
    return await res.json();
  },
  getValueProtected: async (storeId?: string) => {
    const qs = storeId ? `?store_id=${storeId}` : '';
    const res = await authFetch(`${API_BASE_URL}/intelligence/value-protected${qs}`);
    return await res.json();
  },
  getActionEffectiveness: async (storeId?: string) => {
    const qs = storeId ? `?store_id=${storeId}` : '';
    const res = await authFetch(`${API_BASE_URL}/intelligence/action-effectiveness${qs}`);
    return await res.json();
  },
  deployOpportunity: async (oppId: string, payload: { assigned_to?: string; custom_notes?: string } = {}, storeId?: string) => {
    const qs = storeId ? `?store_id=${storeId}` : '';
    const res = await authFetch(`${API_BASE_URL}/intelligence/opportunities/${oppId}/deploy${qs}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    return await res.json();
  },
  evaluateOpportunity: async (oppId: string, payload: { post_action_value?: number; feedback_notes?: string } = {}, storeId?: string) => {
    const qs = storeId ? `?store_id=${storeId}` : '';
    const res = await authFetch(`${API_BASE_URL}/intelligence/opportunities/${oppId}/evaluate${qs}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    return await res.json();
  },
  getStoreRanking: async () => {
    const res = await authFetch(`${API_BASE_URL}/intelligence/store-ranking`);
    return await res.json();
  },

  // Commercial Demo Scenario
  getDemoScenario: async (storeId?: string) => {
    const qs = storeId ? `?store_id=${storeId}` : '';
    const res = await authFetch(`${API_BASE_URL}/intelligence/demo/scenario${qs}`);
    return await res.json();
  },
  stepDemoScenario: async (stage: string, storeId?: string) => {
    const qs = storeId ? `?store_id=${storeId}` : '';
    const res = await authFetch(`${API_BASE_URL}/intelligence/demo/step${qs}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ stage })
    });
    return await res.json();
  },
  resetDemoScenario: async (storeId?: string) => {
    const qs = storeId ? `?store_id=${storeId}` : '';
    const res = await authFetch(`${API_BASE_URL}/intelligence/demo/reset${qs}`, {
      method: 'POST'
    });
    return await res.json();
  },

  // POS Integration Layer V1
  getPOSStatus: async (storeId?: string) => {
    const qs = storeId ? `?store_id=${storeId}` : '';
    const res = await authFetch(`${API_BASE_URL}/pos/status${qs}`);
    return await res.json();
  },
  importPOSCsv: async (file: File | null, rawCsv?: string, dryRun: boolean = false, storeId?: string) => {
    let qs = `?dry_run=${dryRun}`;
    if (storeId) qs += `&store_id=${storeId}`;
    
    let res;
    if (file) {
      const formData = new FormData();
      formData.append('file', file);
      res = await authFetch(`${API_BASE_URL}/pos/import${qs}`, {
        method: 'POST',
        body: formData
      });
    } else {
      const formData = new FormData();
      if (rawCsv) formData.append('raw_csv', rawCsv);
      res = await authFetch(`${API_BASE_URL}/pos/import${qs}`, {
        method: 'POST',
        body: formData
      });
    }
    return await res.json();
  },
  getPOSImports: async (limit: number = 20, storeId?: string) => {
    let qs = `?limit=${limit}`;
    if (storeId) qs += `&store_id=${storeId}`;
    const res = await authFetch(`${API_BASE_URL}/pos/imports${qs}`);
    return await res.json();
  },
  getPOSIssues: async (limit: number = 50, severity?: string, storeId?: string) => {
    let qs = `?limit=${limit}`;
    if (severity) qs += `&severity=${severity}`;
    if (storeId) qs += `&store_id=${storeId}`;
    const res = await authFetch(`${API_BASE_URL}/pos/issues${qs}`);
    return await res.json();
  },
  getPOSCorrelation: async (windowHours: number = 24, bucketMinutes: number = 60, storeId?: string) => {
    let qs = `?window_hours=${windowHours}&bucket_minutes=${bucketMinutes}`;
    if (storeId) qs += `&store_id=${storeId}`;
    const res = await authFetch(`${API_BASE_URL}/pos/correlation${qs}`);
    return await res.json();
  },
  syncPOS: async (storeId?: string) => {
    const qs = storeId ? `?store_id=${storeId}` : '';
    const res = await authFetch(`${API_BASE_URL}/pos/sync${qs}`, {
      method: 'POST'
    });
    return await res.json();
  },
  seedDemoPOS: async (storeId?: string) => {
    const qs = storeId ? `?store_id=${storeId}` : '';
    const res = await authFetch(`${API_BASE_URL}/pos/demo-seed${qs}`, {
      method: 'POST'
    });
    return await res.json();
  },

  // Pilot Validation V1
  getPilotValidation: async (
    baselineHours: number = 24,
    interventionHours: number = 12,
    minQueueSamples: number = 5,
    minTxSamples: number = 10,
    storeId?: string
  ) => {
    let qs = `?baseline_hours=${baselineHours}&intervention_hours=${interventionHours}&min_queue_samples=${minQueueSamples}&min_tx_samples=${minTxSamples}`;
    if (storeId) qs += `&store_id=${storeId}`;
    const res = await authFetch(`${API_BASE_URL}/intelligence/pilot/validation${qs}`);
    return await res.json();
  },
  seedPilotScenario: async (storeId?: string) => {
    const qs = storeId ? `?store_id=${storeId}` : '';
    const res = await authFetch(`${API_BASE_URL}/intelligence/pilot/seed-scenario${qs}`, {
      method: 'POST'
    });
    return await res.json();
  },

  // Pilot Control Center V1
  getPilotControlCenter: async (storeId?: string) => {
    const qs = storeId ? `?store_id=${storeId}` : '';
    const res = await authFetch(`${API_BASE_URL}/pilot/control-center${qs}`);
    return await res.json();
  },

  // Deployment & Admin Setup V2
  getDeploymentStatus: async () => {
    const res = await authFetch(`${API_BASE_URL}/admin/deployment-status`);
    if (!res.ok) throw new Error('Failed to fetch deployment status');
    return await res.json();
  },
  getAdminUsers: async () => {
    const res = await authFetch(`${API_BASE_URL}/admin/users`);
    if (!res.ok) throw new Error('Failed to fetch users');
    return await res.json();
  },
  createAdminUser: async (data: { email: string; password: string; full_name: string; role: string; store_id?: string }) => {
    const res = await authFetch(`${API_BASE_URL}/admin/users`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data)
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Failed to create user');
    }
    return await res.json();
  },
  updateAdminUserStatus: async (userId: string, isActive: boolean) => {
    const res = await authFetch(`${API_BASE_URL}/admin/users/${userId}/status`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ is_active: isActive })
    });
    if (!res.ok) throw new Error('Failed to update user status');
    return await res.json();
  },

  // Camera Discovery & Store Creation V2
  discoverCameras: async () => {
    try {
      const res = await authFetch(`${API_BASE_URL}/cameras/discover`);
      if (res.ok) return await res.json();
    } catch {
      // Fallback
    }
    return { discovered_count: 0, devices: [], guidance: 'No network cameras found automatically.' };
  },
  createStore: async (data: { name: string; address?: string; store_type?: string; size_sqft?: number; counter_count?: number }) => {
    const res = await authFetch(`${API_BASE_URL}/stores`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data)
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Failed to create store');
    }
    return await res.json();
  }
};


