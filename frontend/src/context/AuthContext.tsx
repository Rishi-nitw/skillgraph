import React, { createContext, useContext, useEffect, useState } from 'react';
import { apiFetch, getToken, setToken } from '../api';
import { ModeInfo, User } from '../types';

interface AuthCtx {
  user: User | null;
  loading: boolean;
  modes: ModeInfo | null;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, fullName: string) => Promise<void>;
  logout: () => void;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthCtx>(null as any);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [modes, setModes] = useState<ModeInfo | null>(null);

  const refreshModes = async () => {
    try {
      const m = await apiFetch<ModeInfo>('/api/mode');
      setModes(m);
    } catch {
      // ignore if backend down
    }
  };

  const refreshUser = async () => {
    try {
      const u = await apiFetch<User>('/api/auth/me');
      setUser(u);
    } catch {
      setToken(null);
      setUser({
        user_id: 'demo-guest',
        email: 'guest@skillgraph.local',
        full_name: 'SkillGraph Guest',
        target_role: 'Junior Backend Developer',
        hours_per_week: 8,
        experience_level: 'student',
        onboarding_complete: true,
      });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refreshModes();
    refreshUser();
  }, []);

  const login = async (email: string, password: string) => {
    const res = await apiFetch('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    });
    setToken(res.access_token);
    setUser(res.user);
  };

  const register = async (email: string, password: string, fullName: string) => {
    const res = await apiFetch('/api/auth/register', {
      method: 'POST',
      body: JSON.stringify({ email, password, full_name: fullName }),
    });
    setToken(res.access_token);
    setUser(res.user);
  };

  const logout = () => {
    setToken(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, modes, login, register, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);
