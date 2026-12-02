import { useEffect, useState } from "react";
import { AlertCircle, Loader2, Sparkles } from "lucide-react";
import DescriptionInput from "../components/DescriptionInput";
import ImageUploader from "../components/ImageUploader";
import InputModeSelector from "../components/InputModeSelector";
import LoadingState from "../components/LoadingState";
import PersonalizationPanel from "../components/PersonalizationPanel";
import PlatformSelector from "../components/PlatformSelector";
import ResultTabs from "../components/ResultTabs";
import VideoUploader from "../components/VideoUploader";
import { useAuth } from "../context/AuthContext";
import { trackEvent } from "../services/analytics";
import {
  deleteFavorite,
  fetchPreferences,
  generateCaptions,
  saveFavorite,
  saveGeneration,
} from "../services/api";

export default function Home({ initialDescription = "", onRequireAuth }) {
  const { user, accessToken } = useAuth();

  const [inputMode, setInputMode] = useState("text");
  const [description, setDescription] = useState(initialDescription);

  const [imageFile, setImageFile] = useState(null);
  const [imagePreviewUrl, setImagePreviewUrl] = useState("");

  const [videoFile, setVideoFile] = useState(null);
  const [videoPreviewUrl, setVideoPreviewUrl] = useState("");

  const [selectedPlatforms, setSelectedPlatforms] = useState(["instagram"]);

  const [personalization, setPersonalization] = useState({
    tone: "casual",
    language: "english",
    audience: "general",
    emoji_preference: "auto",
    caption_length: "medium",
    cta: "",
  });

  const [fieldErrors, setFieldErrors] = useState({
    description: "",
    image: "",
    video: "",
    platforms: "",
  });
  const [apiError, setApiError] = useState("");

  const [isGenerating, setIsGenerating] = useState(false);
  const [regeneratingPlatform, setRegeneratingPlatform] = useState(null);
  const [resultsData, setResultsData] = useState(null);
  const [savedGenerationId, setSavedGenerationId] = useState(null);

  const [saveStatus, setSaveStatus] = useState("idle"); // idle | saving | saved
  const [saveError, setSaveError] = useState("");

  // Map of "platform::caption" -> saved favorite ID
  const [favoriteMap, setFavoriteMap] = useState({});

  useEffect(() => {
    if (initialDescription) {
      setDescription(initialDescription);
      setInputMode("text");
    }
  }, [initialDescription]);

  useEffect(() => {
    if (!accessToken) return;
    fetchPreferences(accessToken)
      .then((prefs) => {
        setPersonalization((prev) => ({
          ...prev,
          tone: prefs.default_tone || prev.tone,
          language: prefs.default_language || prev.language,
          audience: prefs.default_audience || prev.audience,
          emoji_preference: prefs.emoji_preference || prev.emoji_preference,
          caption_length: prefs.caption_length || prev.caption_length,
        }));
      })
      .catch(() => {
        // Ignore if preferences not yet created
      });
  }, [accessToken]);

  useEffect(() => {
    return () => {
      if (imagePreviewUrl) URL.revokeObjectURL(imagePreviewUrl);
      if (videoPreviewUrl) URL.revokeObjectURL(videoPreviewUrl);
    };
  }, [imagePreviewUrl, videoPreviewUrl]);

  const handleModeChange = (nextMode) => {
    setInputMode(nextMode);
    setFieldErrors({ description: "", image: "", video: "", platforms: "" });
    setApiError("");
  };

  const handleSelectImage = (file) => {
    if (imagePreviewUrl) URL.revokeObjectURL(imagePreviewUrl);
    setImageFile(file);
    setImagePreviewUrl(URL.createObjectURL(file));
    setFieldErrors((prev) => ({ ...prev, image: "" }));
    setApiError("");
  };

  const handleRemoveImage = () => {
    if (imagePreviewUrl) URL.revokeObjectURL(imagePreviewUrl);
    setImageFile(null);
    setImagePreviewUrl("");
    setFieldErrors((prev) => ({ ...prev, image: "" }));
  };

  const handleSelectVideo = (file) => {
    if (videoPreviewUrl) URL.revokeObjectURL(videoPreviewUrl);
    setVideoFile(file);
    setVideoPreviewUrl(URL.createObjectURL(file));
    setFieldErrors((prev) => ({ ...prev, video: "" }));
    setApiError("");
  };

  const handleRemoveVideo = () => {
    if (videoPreviewUrl) URL.revokeObjectURL(videoPreviewUrl);
    setVideoFile(null);
    setVideoPreviewUrl("");
    setFieldErrors((prev) => ({ ...prev, video: "" }));
  };

  const handleTogglePlatform = (platformId) => {
    setSelectedPlatforms((prev) => {
      const exists = prev.includes(platformId);
      const next = exists
        ? prev.filter((p) => p !== platformId)
        : [...prev, platformId];
      if (next.length > 0) {
        setFieldErrors((err) => ({ ...err, platforms: "" }));
      }
      return next;
    });
  };

  const validateInputs = () => {
    const errors = { description: "", image: "", video: "", platforms: "" };
    let valid = true;

    const hasDesc = Boolean(description.trim());
    const hasImg = Boolean(imageFile);
    const hasVid = Boolean(videoFile);

    if (inputMode === "text" && !hasDesc) {
      errors.description = "Please enter a description for Text mode.";
      valid = false;
    }
    if (inputMode === "image" && !hasImg) {
      errors.image = "Please upload an image for Image mode.";
      valid = false;
    }
    if (inputMode === "image_description" && !hasImg && !hasDesc) {
      errors.image = "Please upload an image or provide a description.";
      valid = false;
    }
    if (inputMode === "video" && !hasVid) {
      errors.video = "Please upload a video for Video mode.";
      valid = false;
    }
    if (inputMode === "video_description" && !hasVid && !hasDesc) {
      errors.video = "Please upload a video or provide a description.";
      valid = false;
    }

    if (selectedPlatforms.length === 0) {
      errors.platforms = "Select at least one target platform.";
      valid = false;
    }

    setFieldErrors(errors);
    return valid;
  };

  const isImageMode = inputMode === "image" || inputMode === "image_description";
  const isVideoMode = inputMode === "video" || inputMode === "video_description";
  const showDescription =
    inputMode === "text" ||
    inputMode === "image_description" ||
    inputMode === "video_description";

  const buildRequestPayload = (platformsOverride = selectedPlatforms) => ({
    description: showDescription ? description : "",
    imageFile: isImageMode ? imageFile : null,
    videoFile: isVideoMode ? videoFile : null,
    platforms: platformsOverride,
    personalization,
  });

  const handleGenerate = async (e) => {
    e?.preventDefault();
    if (isGenerating) return;

    setApiError("");
    if (!validateInputs()) return;

    setIsGenerating(true);
    setResultsData(null);
    setSavedGenerationId(null);
    setFavoriteMap({});
    setSaveStatus("idle");
    setSaveError("");

    trackEvent("generation_started", {
      input_mode: inputMode,
      platforms: selectedPlatforms,
    });

    try {
      const data = await generateCaptions(buildRequestPayload(), accessToken);
      setResultsData(data);
      trackEvent("generation_succeeded", {
        input_mode: data.input_mode,
        platforms: selectedPlatforms,
        status: data.status,
      });
    } catch (error) {
      setApiError(error.message || "Failed to generate captions.");
      trackEvent("generation_failed", {
        input_mode: inputMode,
        platforms: selectedPlatforms,
      });
    } finally {
      setIsGenerating(false);
    }
  };

  const handleRegenerateAll = async () => {
    if (isGenerating || regeneratingPlatform) return;
    setApiError("");
    setRegeneratingPlatform("all");
    setSavedGenerationId(null);
    setFavoriteMap({});
    setSaveStatus("idle");
    setSaveError("");

    try {
      const data = await generateCaptions(buildRequestPayload(), accessToken);
      setResultsData(data);
    } catch (error) {
      setApiError(error.message || "Failed to regenerate captions.");
    } finally {
      setRegeneratingPlatform(null);
    }
  };

  const handleRegeneratePlatform = async (platformId) => {
    if (isGenerating || regeneratingPlatform) return;
    setApiError("");
    setRegeneratingPlatform(platformId);
    setSaveStatus("idle");
    setSaveError("");

    try {
      const data = await generateCaptions(buildRequestPayload([platformId]), accessToken);
      if (data?.results?.[platformId]) {
        setResultsData((prev) => {
          if (!prev) return data;
          const mergedResults = {
            ...prev.results,
            [platformId]: data.results[platformId],
          };
          const allSucceeded = Object.values(mergedResults).every(
            (r) => r.status === "success"
          );
          return {
            ...prev,
            status: allSucceeded ? "success" : "partial_success",
            results: mergedResults,
            message: allSucceeded
              ? "Captions generated successfully."
              : prev.message,
          };
        });
      }
    } catch (error) {
      setApiError(error.message || `Failed to regenerate ${platformId} captions.`);
    } finally {
      setRegeneratingPlatform(null);
    }
  };

  const handleSaveGeneration = async () => {
    if (!user || !accessToken) {
      setSaveError("Please sign in to save generations to your history.");
      onRequireAuth?.();
      return;
    }
    if (!resultsData || saveStatus === "saving" || saveStatus === "saved") return;

    setSaveStatus("saving");
    setSaveError("");

    try {
      const saved = await saveGeneration(
        {
          inputMode: resultsData.input_mode,
          description: showDescription ? description : null,
          platforms: Object.keys(resultsData.results),
          generatedResults: resultsData.results,
          modelName: resultsData.model_name,
          mediaType: resultsData.media_type || "none",
          mediaSummary: resultsData.media_summary || null,
          generationSettings: resultsData.generation_settings || personalization,
        },
        accessToken
      );
      setSavedGenerationId(saved.id || null);
      setSaveStatus("saved");
      trackEvent("caption_saved", { type: "generation", platforms: Object.keys(resultsData.results) });
    } catch (error) {
      setSaveStatus("idle");
      setSaveError(error.message || "Failed to save generation.");
    }
  };

  const handleToggleFavorite = async (platform, item) => {
    if (!user || !accessToken) {
      setSaveError("Please sign in to save individual captions to your favorites.");
      onRequireAuth?.();
      return;
    }

    const key = `${platform}::${item.caption}`;
    const existingId = favoriteMap[key];

    try {
      if (existingId) {
        await deleteFavorite(existingId, accessToken);
        setFavoriteMap((prev) => {
          const next = { ...prev };
          delete next[key];
          return next;
        });
      } else {
        const saved = await saveFavorite(
          {
            generationId: savedGenerationId,
            platform,
            captionText: item.caption,
            hashtags: item.hashtags || [],
          },
          accessToken
        );
        setFavoriteMap((prev) => ({ ...prev, [key]: saved.id }));
        trackEvent("caption_saved", { type: "favorite", platform });
      }
    } catch (error) {
      setSaveError(error.message || "Failed to update favorite.");
    }
  };

  return (
    <div className="space-y-8">
      {/* Hero Heading */}
      <section className="space-y-2.5 text-center max-w-2xl mx-auto">
        <h1 className="text-3xl sm:text-4xl font-bold tracking-tight text-white">
          Social Media Caption Generator
        </h1>
        <p className="text-sm sm:text-base text-zinc-400 leading-relaxed">
          Generate personalized, platform-ready captions and hashtags from text,
          images, or videos using multimodal AI.
        </p>
      </section>

      {/* Main Workspace Card */}
      <form
        onSubmit={handleGenerate}
        className="rounded-2xl border border-surface-border bg-gradient-to-b from-surface-card to-[#16161A] p-5 sm:p-7 shadow-2xl shadow-black/40 space-y-6"
      >
        <InputModeSelector
          mode={inputMode}
          onChange={handleModeChange}
          disabled={isGenerating}
        />

        <div className="space-y-5">
          {isImageMode && (
            <ImageUploader
              imageFile={imageFile}
              previewUrl={imagePreviewUrl}
              onSelectFile={handleSelectImage}
              onRemoveFile={handleRemoveImage}
              error={fieldErrors.image}
              onValidationError={(msg) =>
                setFieldErrors((prev) => ({ ...prev, image: msg }))
              }
              disabled={isGenerating}
            />
          )}

          {isVideoMode && (
            <VideoUploader
              videoFile={videoFile}
              previewUrl={videoPreviewUrl}
              onSelectFile={handleSelectVideo}
              onRemoveFile={handleRemoveVideo}
              error={fieldErrors.video}
              onValidationError={(msg) =>
                setFieldErrors((prev) => ({ ...prev, video: msg }))
              }
              disabled={isGenerating}
            />
          )}

          {showDescription && (
            <DescriptionInput
              value={description}
              onChange={(val) => {
                setDescription(val);
                if (val.trim()) {
                  setFieldErrors((prev) => ({ ...prev, description: "" }));
                }
              }}
              isOptional={
                (inputMode === "image_description" && Boolean(imageFile)) ||
                (inputMode === "video_description" && Boolean(videoFile))
              }
              error={fieldErrors.description}
              disabled={isGenerating}
            />
          )}
        </div>

        <PlatformSelector
          selectedPlatforms={selectedPlatforms}
          onToggle={handleTogglePlatform}
          error={fieldErrors.platforms}
          disabled={isGenerating}
        />

        <PersonalizationPanel
          settings={personalization}
          onChange={setPersonalization}
          disabled={isGenerating}
        />

        {apiError && (
          <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-sm text-rose-200 flex items-start gap-2.5">
            <AlertCircle className="w-4 h-4 text-rose-400 shrink-0 mt-0.5" />
            <span>{apiError}</span>
          </div>
        )}

        <div className="pt-1 flex justify-end">
          <button
            type="submit"
            disabled={isGenerating}
            className="w-full sm:w-auto inline-flex items-center justify-center gap-2.5 px-7 py-3.5 rounded-xl text-sm font-semibold bg-gradient-to-r from-violet-600 to-fuchsia-600 hover:from-violet-500 hover:to-fuchsia-500 text-white shadow-lg shadow-violet-500/25 transition-all duration-200 disabled:opacity-60 disabled:cursor-not-allowed"
          >
            {isGenerating ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                <span>Generating Captions...</span>
              </>
            ) : (
              <>
                <Sparkles className="w-4 h-4" />
                <span>Generate Captions</span>
              </>
            )}
          </button>
        </div>
      </form>

      {/* Loading State */}
      {isGenerating && (
        <LoadingState
          message={
            isVideoMode
              ? "Analyzing video scenes and crafting personalized captions..."
              : isImageMode
              ? "Analyzing your image and crafting personalized captions..."
              : "Crafting unique, personalized captions for your selected platforms..."
          }
        />
      )}

      {/* Results Section */}
      {!isGenerating && resultsData && (
        <ResultTabs
          selectedPlatforms={selectedPlatforms}
          resultsData={resultsData}
          onRegenerateAll={handleRegenerateAll}
          onRegeneratePlatform={handleRegeneratePlatform}
          regeneratingPlatform={regeneratingPlatform}
          onSaveGeneration={handleSaveGeneration}
          saveStatus={saveStatus}
          saveError={saveError}
          favoriteKeys={new Set(Object.keys(favoriteMap))}
          onToggleFavorite={handleToggleFavorite}
        />
      )}
    </div>
  );
}
