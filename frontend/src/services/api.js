import axios from "axios";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "";

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 95000,
});

function authHeaders(accessToken) {
  return accessToken ? { Authorization: `Bearer ${accessToken}` } : {};
}

function extractErrorMessage(error, fallback) {
  if (error?.response?.data?.detail) {
    const detail = error.response.data.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail) && detail.length > 0) {
      return detail[0]?.msg || fallback;
    }
  }
  if (error?.code === "ECONNABORTED") {
    return "Request timed out while waiting for AI generation. Please try again.";
  }
  if (error?.message === "Network Error") {
    return "Unable to reach the backend server. Please ensure FastAPI is running.";
  }
  return error?.message || fallback;
}

export async function generateCaptions(
  {
    description,
    imageFile,
    videoFile,
    platforms,
    personalization = {},
  },
  accessToken = null
) {
  const formData = new FormData();

  if (description && description.trim()) {
    formData.append("description", description.trim());
  }
  if (imageFile) {
    formData.append("image", imageFile);
  }
  if (videoFile) {
    formData.append("video", videoFile);
  }
  platforms.forEach((platform) => {
    formData.append("platforms", platform);
  });

  if (personalization.tone) formData.append("tone", personalization.tone);
  if (personalization.language) formData.append("language", personalization.language);
  if (personalization.audience) formData.append("audience", personalization.audience);
  if (personalization.emoji_preference) {
    formData.append("emoji_preference", personalization.emoji_preference);
  }
  if (personalization.caption_length) {
    formData.append("caption_length", personalization.caption_length);
  }
  if (personalization.cta && personalization.cta.trim()) {
    formData.append("cta", personalization.cta.trim());
  }

  try {
    const response = await apiClient.post("/api/generate", formData, {
      headers: {
        "Content-Type": "multipart/form-data",
        ...authHeaders(accessToken),
      },
    });
    return response.data;
  } catch (error) {
    throw new Error(extractErrorMessage(error, "Failed to generate captions."));
  }
}

export async function saveGeneration(
  {
    inputMode,
    description,
    platforms,
    generatedResults,
    modelName,
    mediaType = "none",
    mediaSummary = null,
    generationSettings = {},
  },
  accessToken
) {
  try {
    const response = await apiClient.post(
      "/api/generations",
      {
        input_mode: inputMode,
        description: description && description.trim() ? description.trim() : null,
        platforms,
        generated_results: generatedResults,
        model_name: modelName,
        media_type: mediaType,
        media_summary: mediaSummary,
        generation_settings: generationSettings,
      },
      { headers: authHeaders(accessToken) }
    );
    return response.data;
  } catch (error) {
    throw new Error(extractErrorMessage(error, "Failed to save generation."));
  }
}

export async function fetchHistory(
  { platform, inputMode, search, page = 1, pageSize = 12 } = {},
  accessToken
) {
  try {
    const params = { page, page_size: pageSize };
    if (platform) params.platform = platform;
    if (inputMode) params.input_mode = inputMode;
    if (search && search.trim()) params.search = search.trim();

    const response = await apiClient.get("/api/history", {
      params,
      headers: authHeaders(accessToken),
    });
    return response.data;
  } catch (error) {
    throw new Error(extractErrorMessage(error, "Failed to load generation history."));
  }
}

export async function deleteHistoryItem(generationId, accessToken) {
  try {
    await apiClient.delete(`/api/history/${generationId}`, {
      headers: authHeaders(accessToken),
    });
  } catch (error) {
    throw new Error(extractErrorMessage(error, "Failed to delete generation."));
  }
}

export async function saveFavorite(
  { generationId = null, platform, captionText, hashtags = [] },
  accessToken
) {
  try {
    const response = await apiClient.post(
      "/api/favorites",
      {
        generation_id: generationId,
        platform,
        caption_text: captionText,
        hashtags,
      },
      { headers: authHeaders(accessToken) }
    );
    return response.data;
  } catch (error) {
    throw new Error(extractErrorMessage(error, "Failed to save caption to favorites."));
  }
}

export async function fetchFavorites(
  { platform, page = 1, pageSize = 15 } = {},
  accessToken
) {
  try {
    const params = { page, page_size: pageSize };
    if (platform) params.platform = platform;

    const response = await apiClient.get("/api/favorites", {
      params,
      headers: authHeaders(accessToken),
    });
    return response.data;
  } catch (error) {
    throw new Error(extractErrorMessage(error, "Failed to load saved captions."));
  }
}

export async function deleteFavorite(captionId, accessToken) {
  try {
    await apiClient.delete(`/api/favorites/${captionId}`, {
      headers: authHeaders(accessToken),
    });
  } catch (error) {
    throw new Error(extractErrorMessage(error, "Failed to remove saved caption."));
  }
}

export async function fetchPreferences(accessToken) {
  try {
    const response = await apiClient.get("/api/preferences", {
      headers: authHeaders(accessToken),
    });
    return response.data;
  } catch (error) {
    throw new Error(extractErrorMessage(error, "Failed to load preferences."));
  }
}

export async function updatePreferences(prefs, accessToken) {
  try {
    const response = await apiClient.put("/api/preferences", prefs, {
      headers: authHeaders(accessToken),
    });
    return response.data;
  } catch (error) {
    throw new Error(extractErrorMessage(error, "Failed to save preferences."));
  }
}

export async function fetchUsage(accessToken) {
  try {
    const response = await apiClient.get("/api/usage", {
      headers: authHeaders(accessToken),
    });
    return response.data;
  } catch (error) {
    throw new Error(extractErrorMessage(error, "Failed to load usage summary."));
  }
}

export async function deleteAccount(accessToken) {
  try {
    const response = await apiClient.delete("/api/account", {
      headers: authHeaders(accessToken),
    });
    return response.data;
  } catch (error) {
    throw new Error(extractErrorMessage(error, "Failed to delete account."));
  }
}

export async function checkHealth() {
  const response = await apiClient.get("/api/health");
  return response.data;
}

// ------------------------------------------------------------------
// Admin API Helpers (Protected by Backend Admin JWT Check)
// ------------------------------------------------------------------
export async function checkAdminStatus(accessToken) {
  try {
    const response = await apiClient.get("/api/admin/me", {
      headers: authHeaders(accessToken),
    });
    return Boolean(response.data?.is_admin);
  } catch {
    return false;
  }
}

export async function fetchAdminOverview({ range = "7d", startDate, endDate }, accessToken) {
  const params = { range };
  if (range === "custom" && startDate && endDate) {
    params.start_date = startDate;
    params.end_date = endDate;
  }
  const response = await apiClient.get("/api/admin/overview", {
    params,
    headers: authHeaders(accessToken),
  });
  return response.data;
}

export async function fetchAdminAnalytics({ range = "7d", startDate, endDate }, accessToken) {
  const params = { range };
  if (range === "custom" && startDate && endDate) {
    params.start_date = startDate;
    params.end_date = endDate;
  }
  const response = await apiClient.get("/api/admin/analytics", {
    params,
    headers: authHeaders(accessToken),
  });
  return response.data;
}

export async function fetchAdminUsers({ page = 1, pageSize = 20, search = "" }, accessToken) {
  const params = { page, page_size: pageSize };
  if (search) params.search = search;
  const response = await apiClient.get("/api/admin/users", {
    params,
    headers: authHeaders(accessToken),
  });
  return response.data;
}

export async function fetchAdminAIUsage({ range = "7d", startDate, endDate }, accessToken) {
  const params = { range };
  if (range === "custom" && startDate && endDate) {
    params.start_date = startDate;
    params.end_date = endDate;
  }
  const response = await apiClient.get("/api/admin/ai-usage", {
    params,
    headers: authHeaders(accessToken),
  });
  return response.data;
}

export async function fetchAdminModelPerformance({ range = "7d", startDate, endDate }, accessToken) {
  const params = { range };
  if (range === "custom" && startDate && endDate) {
    params.start_date = startDate;
    params.end_date = endDate;
  }
  const response = await apiClient.get("/api/admin/model-performance", {
    params,
    headers: authHeaders(accessToken),
  });
  return response.data;
}

export async function fetchAdminSystemHealth(accessToken) {
  const response = await apiClient.get("/api/admin/system-health", {
    headers: authHeaders(accessToken),
  });
  return response.data;
}

export async function fetchAdminActivityLogs(
  { range = "7d", startDate, endDate, status = "", page = 1, pageSize = 25 },
  accessToken
) {
  const params = { range, page, page_size: pageSize };
  if (range === "custom" && startDate && endDate) {
    params.start_date = startDate;
    params.end_date = endDate;
  }
  if (status) params.status = status;
  const response = await apiClient.get("/api/admin/activity-logs", {
    params,
    headers: authHeaders(accessToken),
  });
  return response.data;
}
