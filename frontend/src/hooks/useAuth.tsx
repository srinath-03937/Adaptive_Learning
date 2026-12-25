import React, { createContext, useContext, useEffect, useState, useCallback } from 'react';
import { apiClient, tokenStorage } from '../services/apiClient';
import { Profile, TokenResponse, UserSummary } from '../types';

interface AuthContextValue {
  user: UserSummary | null;
  profile: Profile | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<TokenResponse>;
  register: (payload: {
    full_name: string;
    email: string;
    password: string;
    preferred_language: string;
    education_level?: string;
  }) => Promise<TokenResponse>;
  logout: () => void;
  refreshProfile: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<UserSummary | null>(null);
  const [profile, setProfile] = useState<Profile | null>(null);
  const [loading, setLoading] = useState(true);

  const refreshProfile = useCallback(async () => {
    const token = tokenStorage.getAccess();
    if (!token) {
      setUser(null);
      setProfile(null);
      setLoading(false);
      return;
    }
    try {
      const meRes = await apiClient.get<UserSummary>('/auth/me');
      setUser(meRes.data);
      const profRes = await apiClient.get<Profile>('/profile');
      setProfile(profRes.data);
    } catch {
      tokenStorage.clear();
      setUser(null);
      setProfile(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshProfile();
    const handleAuthCleared = () => {
      setUser(null);
      setProfile(null);
      setLoading(false);
    };
    window.addEventListener('alep:auth-cleared', handleAuthCleared);
    return () => window.removeEventListener('alep:auth-cleared', handleAuthCleared);
  }, [refreshProfile]);

  const login = async (email: string, password: string) => {
    const { data } = await apiClient.post<TokenResponse>('/auth/login', { email, password });
    tokenStorage.set(data.access_token, data.refresh_token);
    setUser(data.user);
    await refreshProfile();
    return data;
  };

  const register = async (payload: {
    full_name: string;
    email: string;
    password: string;
    preferred_language: string;
    education_level?: string;
  }) => {
    const { data } = await apiClient.post<TokenResponse>('/auth/register', payload);
    tokenStorage.set(data.access_token, data.refresh_token);
    setUser(data.user);
    await refreshProfile();
    return data;
  };

  const logout = () => {
    apiClient.post('/auth/logout').catch(() => {});
    tokenStorage.clear();
    setUser(null);
    setProfile(null);
  };

  return (
    <AuthContext.Provider value={{ user, profile, loading, login, register, logout, refreshProfile }}>
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
