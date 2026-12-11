/**
 * Hook to get or create the installation ID
 * Maintains consistency across chat and Flight Recorder
 */

import { useState, useEffect } from "react";
import { v4 as uuidv4 } from "uuid";

const INSTALLATION_ID_KEY = "infera_installation_id";

export function useInstallationId(): string | null {
  const [installationId, setInstallationId] = useState<string | null>(null);

  useEffect(() => {
    // Try to get existing installation ID
    let id = sessionStorage.getItem(INSTALLATION_ID_KEY);
    
    // If not found, check localStorage (for persistence across tabs in same session)
    if (!id) {
      id = localStorage.getItem(INSTALLATION_ID_KEY);
    }
    
    // If still not found, generate new one
    if (!id) {
      id = uuidv4();
      sessionStorage.setItem(INSTALLATION_ID_KEY, id);
      localStorage.setItem(INSTALLATION_ID_KEY, id);
    }
    
    setInstallationId(id);
  }, []);

  return installationId;
}

/**
 * Get installation ID synchronously (after useInstallationId has been called once)
 */
export function getInstallationIdSync(): string | null {
  let id = sessionStorage.getItem(INSTALLATION_ID_KEY);
  if (!id) {
    id = localStorage.getItem(INSTALLATION_ID_KEY);
  }
  if (!id) {
    id = uuidv4();
    sessionStorage.setItem(INSTALLATION_ID_KEY, id);
    localStorage.setItem(INSTALLATION_ID_KEY, id);
  }
  return id;
}
