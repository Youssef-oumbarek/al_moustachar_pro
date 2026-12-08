import {
  InheritanceResult,
  DocumentAnalysisReport,
  PendingReview,
  User,
  EFilingListItem,
  EFilingRecord,
  LawyerOption,
  MediationCreationResponse,
  MediationListItem,
  MediationRecord,
} from '../types';

const API_BASE = `${(import.meta.env.VITE_API_URL ?? '').trim().replace(/\/+$/, '')}/api/v1`;

function getAuthHeaders(): HeadersInit {
  const token = localStorage.getItem('almoustachar_token');
  const headers: HeadersInit = { 'Content-Type': 'application/json' };
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }
  return headers;
}

export const api = {
  async register(full_name: string, email: string, password: string, preferred_language: string): Promise<User> {
    const res = await fetch(`${API_BASE}/auth/register`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ full_name, email, password, preferred_language }),
    });
    if (!res.ok) throw new Error(String(res.status));
    const { access_token, user_id, full_name: name, email: address, role } = await res.json();
    return { token: access_token, user_id, full_name: name, email: address, role };
  },
  // Auth
  async login(email: string, password: string): Promise<User> {
    const res = await fetch(`${API_BASE}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password }),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Échec de connexion');
    }
    const data = await res.json();
    return {
      user_id: data.user_id,
      full_name: data.full_name,
      email: data.email,
      role: data.role,
      token: data.access_token,
    };
  },

  async getMe(): Promise<User> {
    const res = await fetch(`${API_BASE}/auth/me`, { headers: getAuthHeaders() });
    if (!res.ok) throw new Error('Session expirée.');
    const data = await res.json();
    return {
      user_id: data.user_id,
      full_name: data.full_name,
      email: data.email,
      role: data.role,
      token: localStorage.getItem('almoustachar_token') || '',
    };
  },

  async listLawyers(): Promise<LawyerOption[]> {
    const res = await fetch(`${API_BASE}/auth/lawyers`, { headers: getAuthHeaders() });
    if (!res.ok) return [];
    return res.json();
  },

  // Legal Chat
  async sendChatMessage(question: string, language: string, sessionId?: string) {
    const unavailableMessage = language === 'ar'
      ? 'الخدمة القانونية غير متاحة مؤقتاً. يرجى إعادة المحاولة لاحقاً.'
      : "Le service juridique est temporairement indisponible. Veuillez réessayer plus tard.";
    let res: Response;
    try {
      res = await fetch(`${API_BASE}/chat`, {
        method: 'POST',
        headers: getAuthHeaders(),
        body: JSON.stringify({
          question,
          language,
          session_id: sessionId,
          use_rag: true,
        }),
      });
    } catch {
      throw new Error(unavailableMessage);
    }
    if (!res.ok) {
      let msg = unavailableMessage;
      try {
        const err = await res.json();
        if (err.detail) msg = err.detail;
      } catch (_) {}
      throw new Error(msg);
    }
    return res.json();
  },

  // Inheritance
  async calculateInheritance(payload: any): Promise<InheritanceResult> {
    const res = await fetch(`${API_BASE}/inheritance/calculate`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      let msg = 'Erreur lors du calcul de succession.';
      try {
        const err = await res.json();
        if (err.detail) msg = err.detail;
      } catch (_) {}
      throw new Error(msg);
    }
    return res.json();
  },

  // Document Analysis
  async analyzeDocumentText(text: string, language: string, title?: string): Promise<DocumentAnalysisReport> {
    const res = await fetch(`${API_BASE}/documents/analyze-text`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify({ text, language, title }),
    });
    if (!res.ok) {
      let msg = "Erreur lors de l'analyse du document.";
      try {
        const err = await res.json();
        if (err.detail) msg = err.detail;
      } catch (_) {}
      throw new Error(msg);
    }
    return res.json();
  },

  async uploadDocument(file: File, language: string): Promise<DocumentAnalysisReport> {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('language', language);

    const token = localStorage.getItem('almoustachar_token');
    const headers: HeadersInit = {};
    if (token) headers['Authorization'] = `Bearer ${token}`;

    const res = await fetch(`${API_BASE}/documents/upload`, {
      method: 'POST',
      headers,
      body: formData,
    });
    if (!res.ok) {
      let msg = 'Erreur lors du téléversement du document.';
      try {
        const err = await res.json();
        if (err.detail) msg = err.detail;
      } catch (_) {}
      throw new Error(msg);
    }
    return res.json();
  },

  // Jurist HITL Portal
  async getPendingReviews(): Promise<PendingReview[]> {
    const res = await fetch(`${API_BASE}/reviews/pending`, {
      headers: getAuthHeaders(),
    });
    if (!res.ok) {
      throw new Error('Accès réservé aux juristes assermentés.');
    }
    return res.json();
  },

  async submitReviewDecision(reviewId: string, decision: string, comment: string, modifiedAnswer?: string) {
    const res = await fetch(`${API_BASE}/reviews/${reviewId}/decide`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify({
        decision,
        jurist_comment: comment,
        modified_answer: modifiedAnswer,
      }),
    });
    if (!res.ok) {
      throw new Error("Erreur lors de l'enregistrement de la décision juriste.");
    }
    return res.json();
  },

  // Health
  async getHealth() {
    const res = await fetch(`${API_BASE}/health`);
    return res.json();
  },

  // Médiation (الوساطة والصلح)
  async createMediation(payload: any): Promise<MediationCreationResponse> {
    const res = await fetch(`${API_BASE}/mediation`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      let msg = "Erreur lors de l'enregistrement du procès-verbal de médiation.";
      try {
        const err = await res.json();
        if (err.detail) msg = err.detail;
      } catch (_) {}
      throw new Error(msg);
    }
    return res.json();
  },

  async listMediation(): Promise<MediationListItem[]> {
    const res = await fetch(`${API_BASE}/mediation`, { headers: getAuthHeaders() });
    if (!res.ok) return [];
    return res.json();
  },

  async getMediation(reference: string): Promise<MediationRecord> {
    const res = await fetch(`${API_BASE}/mediation/${encodeURIComponent(reference)}`, {
      headers: getAuthHeaders(),
    });
    if (!res.ok) throw new Error('Accord de médiation introuvable.');
    return res.json();
  },

  async updateMediationStatus(
    reference: string,
    status: string,
    event?: string,
    details?: string,
  ) {
    const res = await fetch(`${API_BASE}/mediation/${encodeURIComponent(reference)}/status`, {
      method: 'PATCH',
      headers: getAuthHeaders(),
      body: JSON.stringify({ status, event, details }),
    });
    if (!res.ok) throw new Error('Erreur lors de la mise à jour du statut de médiation.');
    return res.json();
  },

  async assignMediation(
    reference: string,
    assignedLawyerId: string | null,
  ): Promise<MediationRecord> {
    const res = await fetch(`${API_BASE}/mediation/${encodeURIComponent(reference)}/assign`, {
      method: 'PATCH',
      headers: getAuthHeaders(),
      body: JSON.stringify({ assigned_lawyer_id: assignedLawyerId }),
    });
    if (!res.ok) throw new Error("Erreur lors de l'affectation de l'accord.");
    return res.json();
  },

  // E-Filing (إيداع الطلبات)
  async submitEFiling(payload: any): Promise<any> {
    const res = await fetch(`${API_BASE}/efiling`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      let msg = "Erreur lors du dépôt de la requête.";
      try {
        const err = await res.json();
        if (err.detail) msg = err.detail;
      } catch (_) {}
      throw new Error(msg);
    }
    return res.json();
  },

  async listEFiling(): Promise<EFilingListItem[]> {
    const res = await fetch(`${API_BASE}/efiling`, { headers: getAuthHeaders() });
    if (!res.ok) return [];
    return res.json();
  },

  async getEFiling(reference: string): Promise<EFilingRecord> {
    const res = await fetch(`${API_BASE}/efiling/${reference}`, { headers: getAuthHeaders() });
    if (!res.ok) throw new Error("Dossier introuvable.");
    return res.json();
  },

  async updateEFilingStatus(
    reference: string,
    status: string,
    event?: string,
    details?: string,
  ): Promise<EFilingRecord> {
    const res = await fetch(`${API_BASE}/efiling/${reference}/status`, {
      method: 'PATCH',
      headers: getAuthHeaders(),
      body: JSON.stringify({ status, event, details }),
    });
    if (!res.ok) throw new Error("Erreur lors de la mise à jour du statut.");
    return res.json();
  },

  async assignEFiling(reference: string, assignedLawyerId: string | null): Promise<EFilingRecord> {
    const res = await fetch(`${API_BASE}/efiling/${reference}/assign`, {
      method: 'PATCH',
      headers: getAuthHeaders(),
      body: JSON.stringify({ assigned_lawyer_id: assignedLawyerId }),
    });
    if (!res.ok) throw new Error("Erreur lors de l'affectation du dossier.");
    return res.json();
  },
};
