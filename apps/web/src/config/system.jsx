import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { getConfig } from '../api/endpoints.js';
import { useAuth } from '../auth/AuthContext.jsx';
import { setRiskBands } from '../components/status/RiskScore.jsx';

// System configuration read from the backend (`GET /config`): the alert threshold,
// risk-level cutoffs and rule-group weights. Per the product rules the threshold is
// NEVER hard-coded in a component — everything reads it from here.

const FALLBACK = {
  alert_threshold: 25,
  risk_levels: { medium: 25, high: 50, critical: 80 },
  group_weights: { TM: 1.0, FRD: 0.8, WL: 1.4 },
  versions: {},
};

const SystemConfigContext = createContext(null);

export function SystemConfigProvider({ children }) {
  const { authed } = useAuth();
  const [config, setConfig] = useState(FALLBACK);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const reload = useCallback(async () => {
    if (!authed) {
      setConfig(FALLBACK);
      setLoading(false);
      return FALLBACK;
    }
    setLoading(true);
    try {
      const data = await getConfig();
      const next = { ...FALLBACK, ...data };
      setConfig(next);
      setError('');
      return next;
    } catch (e) {
      setError(e.message || 'Không tải được cấu hình hệ thống');
      return config;
    } finally {
      setLoading(false);
    }
  }, [authed]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    reload();
  }, [reload]);

  // Score colours everywhere follow the configured risk-level bands.
  useEffect(() => {
    setRiskBands(config.risk_levels || FALLBACK.risk_levels);
  }, [config.risk_levels]);

  const value = useMemo(() => ({
    threshold: Number(config.alert_threshold) || FALLBACK.alert_threshold,
    riskLevels: config.risk_levels || FALLBACK.risk_levels,
    weights: config.group_weights || FALLBACK.group_weights,
    versions: config.versions || {},
    loading,
    error,
    reload,
  }), [config, loading, error, reload]);

  return <SystemConfigContext.Provider value={value}>{children}</SystemConfigContext.Provider>;
}

export function useSystemConfig() {
  const ctx = useContext(SystemConfigContext);
  if (!ctx) throw new Error('useSystemConfig phải được dùng bên trong <SystemConfigProvider>');
  return ctx;
}

