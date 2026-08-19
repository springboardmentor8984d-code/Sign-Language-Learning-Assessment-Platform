import React, { createContext, useContext, useState, useEffect } from 'react';

export type CameraLightingMode = 'normal' | 'boost' | 'studio' | 'night' | 'high-contrast';
export type AppThemeMode = 'dark' | 'light' | 'amoled';

interface LightingContextType {
  // Camera feed computer vision lighting/filtering
  cameraLighting: CameraLightingMode;
  setCameraLighting: (mode: CameraLightingMode) => void;
  // Global app theme
  theme: AppThemeMode;
  setTheme: (theme: AppThemeMode) => void;
  toggleTheme: () => void;
}

const LightingContext = createContext<LightingContextType | undefined>(undefined);

export const LightingProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [cameraLighting, setCameraLightingState] = useState<CameraLightingMode>(() => {
    try {
      const saved = localStorage.getItem('sllap_camera_lighting');
      if (saved && ['normal', 'boost', 'studio', 'night', 'high-contrast'].includes(saved)) {
        return saved as CameraLightingMode;
      }
    } catch {}
    return 'boost';
  });

  const [theme, setThemeState] = useState<AppThemeMode>(() => {
    try {
      const saved = localStorage.getItem('sllap_app_theme');
      if (saved && ['dark', 'light', 'amoled'].includes(saved)) {
        return saved as AppThemeMode;
      }
    } catch {}
    return 'light';
  });

  const setCameraLighting = (mode: CameraLightingMode) => {
    setCameraLightingState(mode);
    try {
      localStorage.setItem('sllap_camera_lighting', mode);
    } catch {}
  };

  const setTheme = (t: AppThemeMode) => {
    setThemeState(t);
    try {
      localStorage.setItem('sllap_app_theme', t);
    } catch {}
  };

  const toggleTheme = () => {
    setTheme(theme === 'dark' ? 'light' : theme === 'light' ? 'amoled' : 'dark');
  };

  useEffect(() => {
    const root = document.documentElement;
    if (theme === 'light') {
      root.classList.add('light-mode');
      root.classList.remove('amoled-mode');
    } else if (theme === 'amoled') {
      root.classList.add('amoled-mode');
      root.classList.remove('light-mode');
    } else {
      root.classList.remove('light-mode', 'amoled-mode');
    }
  }, [theme]);

  return (
    <LightingContext.Provider
      value={{
        cameraLighting,
        setCameraLighting,
        theme,
        setTheme,
        toggleTheme
      }}
    >
      {children}
    </LightingContext.Provider>
  );
};

export const useLighting = () => {
  const context = useContext(LightingContext);
  if (!context) {
    throw new Error('useLighting must be used within a LightingProvider');
  }
  return context;
};
