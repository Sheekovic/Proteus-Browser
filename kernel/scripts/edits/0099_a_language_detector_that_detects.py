"""Applies the in-place edit of patch 0099 to a Chromium checkout: a profile of Google
Chrome has a language detector that is there and detects, as Chrome's is.

Chrome's built-in LanguageDetector runs a small model (TFLite, some 400 KB) that Google
Chrome fetches by itself, through the optimization guide, soon after it first runs:
every Chrome read (three Galaxies, a Mac, two Windows computers) answers
availability() with "available", and a page can create() one without a click and
detect() a text's language. A Chromium build is offered no model (the guide's servers
answer only Google Chrome), and patch 0050 made a Chrome profile say "downloadable",
with a create() that never ended, as a Chrome that has not fetched it yet; but no
Chrome stays so for long, and a page that waits for the detector waited for ever.

Chromium has such a model in its own tree, under its own licence: the one its tests of
language detection use (components/test/data/translate/valid_model.tflite, detecting
English and Arabic in them). The release puts it beside the kernel as
proteus_language_detection.tflite, and for a profile of Google Chrome (a computer's,
or an Android phone's, as patch 0085 counts them) the browser's model service now
takes that file as the model the guide would have brought, and keeps it when the
guide says it has none. The manager starts a profile with the guide's hints off
(OptimizationHints: they would ask Google's servers), and without them the model
service was never made; for such a profile it is now made without the guide, holding
the file alone. The detector is then "available", create() makes one, and detect()
answers from the model. Chrome's page translation, which detects a page's language
with the same model, has it too. Another vendor's browser, and a phone that is not
Android's, are left as they were; without a profile nothing changes.
usage: 0099_a_language_detector_that_detects.py <chromium-src-dir>"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
SERVICE = "components/language_detection/core/browser/language_detection_model_service.cc"
SERVICE_H = "components/language_detection/core/browser/language_detection_model_service.h"
FACTORY = "chrome/browser/language_detection/language_detection_model_service_factory.cc"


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


# Where the model is, for a profile of Google Chrome.
edit(
    SERVICE_H,
    "}  //  namespace language_detection\n",
    "// Proteus: see patch 0099. Whether this is a profile of Google Chrome, a\n"
    "// computer's or an Android phone's, which has the language detection model that\n"
    "// comes beside the kernel, and where that is (|path| may be null).\n"
    "bool ProteusLanguageDetectionModel(base::FilePath* path);\n"
    "\n"
    "}  //  namespace language_detection\n",
)

edit(
    SERVICE,
    '#include "components/language_detection/core/browser/language_detection_model_provider.h"\n',
    '#include "components/language_detection/core/browser/language_detection_model_provider.h"\n'
    "\n"
    '#include "base/base_paths.h"\n'
    '#include "base/files/file_path.h"\n'
    '#include "base/path_service.h"\n'
    '#include "base/proteus/proteus_config.h"\n',
)

edit(
    SERVICE,
    "namespace language_detection {\n"
    "\n"
    "LanguageDetectionModelService::LanguageDetectionModelService(\n",
    "namespace language_detection {\n"
    "\n"
    "// Proteus: see patch 0099.\n"
    "bool ProteusLanguageDetectionModel(base::FilePath* path) {\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  if (!proteus.active || !proteus.chrome_object ||\n"
    "      (proteus.mobile &&\n"
    '       (!proteus.ua_data || proteus.ua_data->platform != "Android"))) {\n'
    "    return false;\n"
    "  }\n"
    "  base::FilePath folder;\n"
    "  if (!base::PathService::Get(base::DIR_EXE, &folder)) {\n"
    "    return false;\n"
    "  }\n"
    "  if (path) {\n"
    '    *path = folder.AppendASCII("proteus_language_detection.tflite");\n'
    "  }\n"
    "  return true;\n"
    "}\n"
    "\n"
    "LanguageDetectionModelService::LanguageDetectionModelService(\n",
)

# The service may be made without the guide: it then holds the profile's model alone.
edit(
    SERVICE,
    "      opt_guide_(opt_guide) {\n"
    "  opt_guide_->AddObserverForOptimizationTargetModel(\n"
    "      optimization_guide::proto::OPTIMIZATION_TARGET_LANGUAGE_DETECTION,\n"
    "      /*model_metadata=*/std::nullopt, background_task_runner, this);\n"
    "}\n",
    "      opt_guide_(opt_guide) {\n"
    "  // Proteus: see patch 0099. Without the guide (null) only the profile's model.\n"
    "  if (opt_guide_) {\n"
    "    opt_guide_->AddObserverForOptimizationTargetModel(\n"
    "        optimization_guide::proto::OPTIMIZATION_TARGET_LANGUAGE_DETECTION,\n"
    "        /*model_metadata=*/std::nullopt, background_task_runner, this);\n"
    "  }\n"
    "  // The model the guide would have brought.\n"
    "  base::FilePath proteus_model;\n"
    "  if (ProteusLanguageDetectionModel(&proteus_model)) {\n"
    "    ReplaceModelFile(proteus_model);\n"
    "  }\n"
    "}\n",
)

edit(
    SERVICE,
    "LanguageDetectionModelService::~LanguageDetectionModelService() {\n"
    "  opt_guide_->RemoveObserverForOptimizationTargetModel(\n"
    "      optimization_guide::proto::OPTIMIZATION_TARGET_LANGUAGE_DETECTION, this);\n",
    "LanguageDetectionModelService::~LanguageDetectionModelService() {\n"
    "  // Proteus: see patch 0099.\n"
    "  if (opt_guide_) {\n"
    "    opt_guide_->RemoveObserverForOptimizationTargetModel(\n"
    "        optimization_guide::proto::OPTIMIZATION_TARGET_LANGUAGE_DETECTION, this);\n"
    "  }\n",
)

edit(
    SERVICE,
    "  if (!model_info.has_value()) {\n"
    "    // Start returning the invalid file as the model has been explicitly made\n"
    "    // unavailable.\n"
    "    UnloadModelFile();\n",
    "  if (!model_info.has_value()) {\n"
    "    // Proteus: see patch 0099. The guide has none: the profile keeps its own.\n"
    "    base::FilePath proteus_model;\n"
    "    if (ProteusLanguageDetectionModel(&proteus_model)) {\n"
    "      ReplaceModelFile(proteus_model);\n"
    "      return;\n"
    "    }\n"
    "    // Start returning the invalid file as the model has been explicitly made\n"
    "    // unavailable.\n"
    "    UnloadModelFile();\n",
)

# Without the guide's hints there is no guide to take the model from: a profile of
# Google Chrome has its own all the same.
edit(
    FACTORY,
    "        background_task_runner);\n"
    "  }\n"
    "  return nullptr;\n"
    "}\n",
    "        background_task_runner);\n"
    "  }\n"
    "  // Proteus: see patch 0099. The guide is off (the manager switches its hints\n"
    "  // off, which would ask Google's servers): the profile's model without it.\n"
    "  if (language_detection::ProteusLanguageDetectionModel(nullptr)) {\n"
    "    return std::make_unique<language_detection::LanguageDetectionModelService>(\n"
    "        nullptr, base::ThreadPool::CreateSequencedTaskRunner(\n"
    "                     {base::MayBlock(), base::TaskPriority::BEST_EFFORT}));\n"
    "  }\n"
    "  return nullptr;\n"
    "}\n",
)
