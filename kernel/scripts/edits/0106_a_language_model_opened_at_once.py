"""Applies the in-place edit of patch 0106 to a Chromium checkout: a profile's language
detection model is opened at once, and a page that asks before it is open is answered
when it is.

Patch 0099 gives a profile of Google Chrome the language detection model that comes
beside the kernel. Built into the kernel of 0.1.14, its detector still answered
"downloadable", three seconds after the page loaded too: the model service opens its
file on a task runner of the lowest priority (BEST_EFFORT), and Chrome holds such tasks
back until its start is complete (BrowserMainLoop's best-effort fence), which a browser
without a window (headless) may never reach and one with a window reaches only after
its first page. Until then no model was ever set, and the browser told a page its model
was to be downloaded.

For a profile that has the model, the service's runner is now of the priority of what
the user sees (USER_VISIBLE), so the file is opened at once; and a page that asks
whether the detector is there while the file is still being opened waits for it, as
one that asks for the model itself already did, and is told "available" (or, with no
file beside the kernel, what patch 0050 tells it). Without a profile, or for a browser
that has no such model, nothing changes.
usage: 0106_a_language_model_opened_at_once.py <chromium-src-dir>   (after 0099)"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
FACTORY = "chrome/browser/language_detection/language_detection_model_service_factory.cc"
DRIVER = "components/language_detection/content/browser/content_language_detection_driver.cc"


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


# The guide's branch: the profile's model is opened at once.
edit(
    FACTORY,
    "  if (global_state_service) {\n"
    "    scoped_refptr<base::SequencedTaskRunner> background_task_runner =\n"
    "        base::ThreadPool::CreateSequencedTaskRunner(\n"
    "            {base::MayBlock(), base::TaskPriority::BEST_EFFORT});\n",
    "  if (global_state_service) {\n"
    "    // Proteus: see patch 0106. A profile's own model is opened at once, not\n"
    "    // after the browser's start is complete.\n"
    "    scoped_refptr<base::SequencedTaskRunner> background_task_runner =\n"
    "        base::ThreadPool::CreateSequencedTaskRunner(\n"
    "            {base::MayBlock(),\n"
    "             language_detection::ProteusLanguageDetectionModel(nullptr)\n"
    "                 ? base::TaskPriority::USER_VISIBLE\n"
    "                 : base::TaskPriority::BEST_EFFORT});\n",
)

# The branch without the guide (patch 0099) holds the profile's model alone.
edit(
    FACTORY,
    "        nullptr, base::ThreadPool::CreateSequencedTaskRunner(\n"
    "                     {base::MayBlock(), base::TaskPriority::BEST_EFFORT}));\n",
    "        nullptr, base::ThreadPool::CreateSequencedTaskRunner(\n"
    "                     {base::MayBlock(), base::TaskPriority::USER_VISIBLE}));\n",
)

edit(
    DRIVER,
    '#include "components/language_detection/core/browser/language_detection_model_provider.h"\n',
    '#include "components/language_detection/core/browser/language_detection_model_provider.h"\n'
    "\n"
    '#include "base/files/file_path.h"\n'
    '#include "base/functional/bind.h"\n'
    '#include "base/functional/callback_helpers.h"\n'
    '#include "base/task/thread_pool.h"\n',
)

edit(
    DRIVER,
    "namespace language_detection {\n",
    "namespace language_detection {\n"
    "\n"
    "// Proteus: see patch 0099 (language_detection_model_service.h, not included\n"
    "// here for the optimization guide's generated headers it brings).\n"
    "bool ProteusLanguageDetectionModel(base::FilePath* path);\n",
)

edit(
    DRIVER,
    "  if (language_detection_model_provider_->HasModelEverBeenSet()) {\n"
    "    std::move(callback).Run(mojom::LanguageDetectionModelStatus::kNotAvailable);\n"
    "    return;\n"
    "  }\n",
    "  if (language_detection_model_provider_->HasModelEverBeenSet()) {\n"
    "    std::move(callback).Run(mojom::LanguageDetectionModelStatus::kNotAvailable);\n"
    "    return;\n"
    "  }\n"
    "  // Proteus: see patch 0106. The profile's model is being opened: the answer\n"
    "  // waits for it, as a request for the model itself does.\n"
    "  if (ProteusLanguageDetectionModel(nullptr)) {\n"
    "    language_detection_model_provider_->GetLanguageDetectionModelFile(\n"
    "        base::BindOnce(\n"
    "            [](GetLanguageDetectionModelStatusCallback callback,\n"
    "               base::File file) {\n"
    "              const bool valid = file.IsValid();\n"
    "              // Closed where blocking is allowed.\n"
    "              base::ThreadPool::PostTask(\n"
    "                  FROM_HERE, {base::MayBlock()},\n"
    "                  base::DoNothingWithBoundArgs(std::move(file)));\n"
    "              std::move(callback).Run(\n"
    "                  valid ? mojom::LanguageDetectionModelStatus::kReadily\n"
    "                        : mojom::LanguageDetectionModelStatus::kNotAvailable);\n"
    "            },\n"
    "            std::move(callback)));\n"
    "    return;\n"
    "  }\n",
)
