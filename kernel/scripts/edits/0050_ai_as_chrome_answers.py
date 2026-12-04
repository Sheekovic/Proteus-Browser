"""Applies the in-place edit of patch 0050 to a Chromium checkout: Chrome's built-in
AI is answered for as Google Chrome answers for it.

Chrome has a language model built in (LanguageModel, Summarizer, LanguageDetector and
their kin). A page asks each of them `availability()`, and a Google Chrome that has
never used them says "downloadable": the model is fetched from Google the first time
a page creates one after a click. Which models there are, Google's servers tell
Google Chrome; a Chromium build is told of none and says "unavailable", on any
machine. That one word tells Chrome from Chromium.

For a profile of Chrome on a computer the answers are now Chrome's:

  - `availability()` is "downloadable" where this build has no model to offer. What a
    page asked for that Chrome has in no case (a language it does not know, a picture
    as output) is still "unavailable": those are decided before the model is looked
    for, and are left as they are.
  - `create()` without a click is refused with NotAllowedError, as Chrome refuses it.
    After a click Chrome starts fetching some gigabytes and the promise stays open
    until they are there; here it stays open, and nothing is fetched. From then on
    Chrome says "downloading" to every page, and so does the profile: that a fetch
    was started is kept with the profile's browser data.

In the browser process the two interfaces are switched on for such a profile (they
are off in a build that is not Google's), so that its own checks of what the page
asked for run as they do in Chrome, before the model is looked for.

A profile that states less than 8 GB of memory keeps "unavailable" for the language
model and what is built on it, as a small computer has it in Chrome; the language
detector is a small model every computer's Chrome offers. A phone profile and a
profile of another vendor's browser are not touched.
usage: 0050_ai_as_chrome_answers.py <chromium-src-dir>"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
AI = "third_party/blink/renderer/modules/ai/"


def edit(rel, old, new):
    path = SRC / rel
    text = path.read_text(encoding="utf-8")
    if new in text:
        print("already applied:", rel)
        return
    if text.count(old) != 1:
        sys.exit("anchor not found exactly once in %s: %r" % (rel, old))
    path.write_text(text.replace(old, new), encoding="utf-8", newline="\n")
    print("edited:", rel)


# --- The two questions, asked in one place.

edit(
    AI + "availability.h",
    "MODULES_EXPORT V8Availability AvailabilityToV8(Availability availability);\n",
    "MODULES_EXPORT V8Availability AvailabilityToV8(Availability availability);\n"
    "\n"
    "// Proteus (patch 0050): whether `result`, a model this build cannot offer, is\n"
    "// answered for as Google Chrome answers on the profile's computer: a model that\n"
    "// can be fetched.\n"
    "MODULES_EXPORT bool ProteusModelIsDownloadable(\n"
    "    mojom::blink::ModelAvailabilityCheckResult result);\n"
    "// The same for the language detector's model, which every computer's Chrome\n"
    "// offers.\n"
    "MODULES_EXPORT bool ProteusDetectorIsDownloadable();\n",
)

edit(
    AI + "availability.cc",
    '#include "base/metrics/histogram_functions.h"\n',
    '#include "base/metrics/histogram_functions.h"\n'
    '#include "base/proteus/proteus_config.h"\n',
)

edit(
    AI + "availability.cc",
    "Availability ConvertModelAvailabilityCheckResult(\n"
    "    ModelAvailabilityCheckResult result) {\n"
    "  switch (result) {\n",
    "// Proteus: see patch 0050.\n"
    "bool ProteusDetectorIsDownloadable() {\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  return proteus.active && !proteus.mobile && proteus.chrome_object;\n"
    "}\n"
    "\n"
    "bool ProteusModelIsDownloadable(ModelAvailabilityCheckResult result) {\n"
    "  if (!ProteusDetectorIsDownloadable()) {\n"
    "    return false;\n"
    "  }\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  if (proteus.device_memory && *proteus.device_memory < 8) {\n"
    "    return false;\n"
    "  }\n"
    "  switch (result) {\n"
    "    // What this build or this machine lacks, and Chrome on the profile's\n"
    "    // computer does not.\n"
    "    case ModelAvailabilityCheckResult::kUnavailableServiceNotRunning:\n"
    "    case ModelAvailabilityCheckResult::kUnavailableUnknown:\n"
    "    case ModelAvailabilityCheckResult::kUnavailableConfigNotAvailableForFeature:\n"
    "    case ModelAvailabilityCheckResult::kUnavailableGpuBlocked:\n"
    "    case ModelAvailabilityCheckResult::kUnavailableSafetyModelNotAvailable:\n"
    "    case ModelAvailabilityCheckResult::\n"
    "        kUnavailableSafetyConfigNotAvailableForFeature:\n"
    "    case ModelAvailabilityCheckResult::kUnavailableFeatureExecutionNotEnabled:\n"
    "    case ModelAvailabilityCheckResult::kUnavailableValidationPending:\n"
    "    case ModelAvailabilityCheckResult::kUnavailableValidationFailed:\n"
    "    case ModelAvailabilityCheckResult::kUnavailableModelNotEligible:\n"
    "    case ModelAvailabilityCheckResult::kUnavailableInsufficientDiskSpace:\n"
    "    case ModelAvailabilityCheckResult::\n"
    "        kUnavailableInsufficientDiskSpaceForCaches:\n"
    "      return true;\n"
    "    // What the page asked for and Chrome has in no case, and the rest.\n"
    "    default:\n"
    "      return false;\n"
    "  }\n"
    "}\n"
    "\n"
    "Availability ConvertModelAvailabilityCheckResult(\n"
    "    ModelAvailabilityCheckResult result) {\n"
    "  if (ProteusModelIsDownloadable(result)) {\n"
    "    return Availability::kDownloadable;\n"
    "  }\n"
    "  switch (result) {\n",
)

edit(
    AI + "availability.cc",
    "    case language_detection::mojom::blink::LanguageDetectionModelStatus::\n"
    "        kNotAvailable:\n"
    "      return HandleModelAvailabilityCheckResult(\n",
    "    case language_detection::mojom::blink::LanguageDetectionModelStatus::\n"
    "        kNotAvailable:\n"
    "      // Proteus: see patch 0050.\n"
    "      if (ProteusDetectorIsDownloadable()) {\n"
    "        return HandleModelAvailabilityCheckResult(\n"
    "            execution_context, AIMetrics::AISessionType::kLanguageDetector,\n"
    "            mojom::blink::ModelAvailabilityCheckResult::kDownloadable);\n"
    "      }\n"
    "      return HandleModelAvailabilityCheckResult(\n",
)

# --- Creating one: refused without a click as Chrome refuses it (the code that is
# there does that, now that the answer is "downloadable"). After a click the request
# goes to the browser process, which keeps it open (below). The language detector's
# model is asked for in another way, and its promise is left open here.

edit(
    AI + "on_device_translation/language_detector.cc",
    "    if (!context->IsServiceWorkerGlobalScope() &&\n"
    "        RequiresUserActivation(result) &&\n"
    "        !MeetsUserActivationRequirements(window)) {\n"
    "      GetResolver()->RejectWithDOMException(\n"
    "          DOMExceptionCode::kNotAllowedError,\n"
    "          kExceptionMessageUserActivationRequired);\n"
    "      Cleanup();\n"
    "      return;\n"
    "    }\n",
    "    // Proteus: see patch 0050.\n"
    "    const bool proteus_fetches =\n"
    "        result == language_detection::mojom::blink::\n"
    "                      LanguageDetectionModelStatus::kNotAvailable &&\n"
    "        ProteusDetectorIsDownloadable();\n"
    "    if (!context->IsServiceWorkerGlobalScope() &&\n"
    "        (RequiresUserActivation(result) || proteus_fetches) &&\n"
    "        !MeetsUserActivationRequirements(window)) {\n"
    "      GetResolver()->RejectWithDOMException(\n"
    "          DOMExceptionCode::kNotAllowedError,\n"
    "          kExceptionMessageUserActivationRequired);\n"
    "      Cleanup();\n"
    "      return;\n"
    "    }\n"
    "    if (proteus_fetches) {\n"
    "      return;\n"
    "    }\n",
)

# --- In the browser process: the checks of what a page asked for run before the
# model is looked for, but only where the interface is switched on.

MANAGER = "chrome/browser/ai/ai_manager.cc"

edit(
    MANAGER,
    '#include "base/feature_list.h"\n',
    '#include "base/feature_list.h"\n'
    '#include "base/proteus/proteus_config.h"\n',
)

edit(
    MANAGER,
    "bool AIManager::IsPromptApiEnabled() const {\n",
    "// Proteus: see patch 0050.\n"
    "static bool ProteusAnswersAsChrome() {\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  return proteus.active && !proteus.mobile && proteus.chrome_object;\n"
    "}\n"
    "\n"
    "bool AIManager::IsPromptApiEnabled() const {\n"
    "  if (ProteusAnswersAsChrome()) {\n"
    "    return true;\n"
    "  }\n",
)

edit(
    MANAGER,
    "    CanCreateSummarizerCallback callback) {\n"
    "  if (!base::FeatureList::IsEnabled(blink::features::kAISummarizationAPI)) {\n",
    "    CanCreateSummarizerCallback callback) {\n"
    "  if (!ProteusAnswersAsChrome() &&\n"
    "      !base::FeatureList::IsEnabled(blink::features::kAISummarizationAPI)) {\n",
)

# The "On-device AI" setting is on in a Google Chrome nobody changed, and off in this
# build, where nothing would stand behind it.
edit(
    MANAGER,
    "  if (!local_state->GetBoolean(\n"
    "          optimization_guide::model_execution::prefs::localstate::\n"
    "              kOnDeviceAiUserSettingsEnabled)) {\n"
    "    MaybeLogOnDeviceAiSettingsDisabledWarning();\n",
    "  if (!ProteusAnswersAsChrome() &&\n"
    "      !local_state->GetBoolean(\n"
    "          optimization_guide::model_execution::prefs::localstate::\n"
    "              kOnDeviceAiUserSettingsEnabled)) {\n"
    "    MaybeLogOnDeviceAiSettingsDisabledWarning();\n",
)

# --- A model's creation, once a page was allowed to start it: the request is kept
# open, as it is while Chrome fetches, and from then on the answer is "downloading".

edit(
    "components/optimization_guide/core/model_execution/model_execution_prefs.cc",
    "void RegisterLocalStatePrefs(PrefRegistrySimple* registry) {\n",
    "void RegisterLocalStatePrefs(PrefRegistrySimple* registry) {\n"
    "  // Proteus (patch 0050): a page started the fetch of the built-in model.\n"
    '  registry->RegisterBooleanPref("proteus.ai_fetch_started", false);\n',
)

edit(
    MANAGER,
    '#include "base/proteus/proteus_config.h"\n',
    '#include "base/no_destructor.h"\n'
    '#include "base/proteus/proteus_config.h"\n',
)

edit(
    MANAGER,
    "bool AIManager::IsPromptApiEnabled() const {\n"
    "  if (ProteusAnswersAsChrome()) {\n",
    "// A fetch that a page started: its request is kept, unanswered, and the profile\n"
    "// remembers that there was one.\n"
    "template <typename Client>\n"
    "static void ProteusStartFetch(mojo::PendingRemote<Client> client) {\n"
    "  g_browser_process->local_state()->SetBoolean(\"proteus.ai_fetch_started\",\n"
    "                                               true);\n"
    "  static base::NoDestructor<std::vector<mojo::ScopedMessagePipeHandle>>\n"
    "      waiting;\n"
    "  if (waiting->size() < 512) {\n"
    "    waiting->push_back(client.PassPipe());\n"
    "  }\n"
    "}\n"
    "\n"
    "// What is said of a model this build cannot offer, once its fetch was started.\n"
    "static blink::mojom::ModelAvailabilityCheckResult ProteusWhileFetching(\n"
    "    blink::mojom::ModelAvailabilityCheckResult result) {\n"
    "  using Result = blink::mojom::ModelAvailabilityCheckResult;\n"
    "  if (result == Result::kAvailable || result == Result::kDownloadable ||\n"
    "      result == Result::kDownloading || !ProteusAnswersAsChrome() ||\n"
    "      !g_browser_process->local_state()->GetBoolean(\n"
    "          \"proteus.ai_fetch_started\")) {\n"
    "    return result;\n"
    "  }\n"
    "  return Result::kDownloading;\n"
    "}\n"
    "\n"
    "bool AIManager::IsPromptApiEnabled() const {\n"
    "  if (ProteusAnswersAsChrome()) {\n",
)

edit(
    MANAGER,
    "  CHECK(options);\n"
    "  if (!IsPromptApiEnabled()) {\n",
    "  CHECK(options);\n"
    "  // Proteus: see patch 0050.\n"
    "  if (ProteusAnswersAsChrome()) {\n"
    "    ProteusStartFetch(std::move(client));\n"
    "    return;\n"
    "  }\n"
    "  if (!IsPromptApiEnabled()) {\n",
)

edit(
    MANAGER,
    "void AIManager::CreateSummarizer(\n"
    "    mojo::PendingRemote<blink::mojom::AIManagerCreateSummarizerClient> client,\n"
    "    blink::mojom::AISummarizerCreateOptionsPtr options,\n"
    "    mojo::PendingRemote<on_device_model::mojom::DownloadObserver> monitor) {\n",
    "void AIManager::CreateSummarizer(\n"
    "    mojo::PendingRemote<blink::mojom::AIManagerCreateSummarizerClient> client,\n"
    "    blink::mojom::AISummarizerCreateOptionsPtr options,\n"
    "    mojo::PendingRemote<on_device_model::mojom::DownloadObserver> monitor) {\n"
    "  // Proteus: see patch 0050.\n"
    "  if (ProteusAnswersAsChrome()) {\n"
    "    ProteusStartFetch(std::move(client));\n"
    "    return;\n"
    "  }\n",
)

WRAP = (
    "  // Proteus: see patch 0050.\n"
    "  callback = base::BindOnce(\n"
    "      [](decltype(callback) answer,\n"
    "         blink::mojom::ModelAvailabilityCheckResult result) {\n"
    "        std::move(answer).Run(ProteusWhileFetching(result));\n"
    "      },\n"
    "      std::move(callback));\n"
)

edit(
    MANAGER,
    "  if (base::FeatureList::IsEnabled(\n"
    "          optimization_guide::kOptimizationGuideManifestBroker)) {\n"
    "    CanCreateSessionWithConfig<\n"
    "        optimization_guide::proto::PromptApiFeatureConfig>(\n"
    "        optimization_guide::mojom::OnDeviceFeature::kPromptApi,\n"
    "        input_capabilities, std::move(callback));\n",
    WRAP +
    "  if (base::FeatureList::IsEnabled(\n"
    "          optimization_guide::kOptimizationGuideManifestBroker)) {\n"
    "    CanCreateSessionWithConfig<\n"
    "        optimization_guide::proto::PromptApiFeatureConfig>(\n"
    "        optimization_guide::mojom::OnDeviceFeature::kPromptApi,\n"
    "        input_capabilities, std::move(callback));\n",
)

edit(
    MANAGER,
    "  if (base::FeatureList::IsEnabled(\n"
    "          optimization_guide::kOptimizationGuideManifestBroker)) {\n"
    "    CanCreateSessionWithConfig<\n"
    "        optimization_guide::proto::SummarizerFeatureConfig>(\n",
    WRAP +
    "  if (base::FeatureList::IsEnabled(\n"
    "          optimization_guide::kOptimizationGuideManifestBroker)) {\n"
    "    CanCreateSessionWithConfig<\n"
    "        optimization_guide::proto::SummarizerFeatureConfig>(\n",
)
