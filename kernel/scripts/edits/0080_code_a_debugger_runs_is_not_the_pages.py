"""Applies the in-place edit of patch 0080 to a Chromium checkout (V8): code that a
debugger client had run in a page is not in the page's stacks.

A script that drives a profile reads a page by having code run in it: Puppeteer,
Playwright and Selenium send it with DevTools' Runtime.evaluate or Runtime.callFunctionOn.
When that code calls a function of the page, the function can look at who called it:

  new Error().stack       has a frame of the script's code: "pptr:evaluate" from
                          Puppeteer (its //# sourceURL), an eval frame from Playwright
                          and Selenium ("at eval (eval at evaluate ...)")
  fn.caller               a sloppy function's caller is the script's own function,
                          whose text is the library's

Both are what pages that look for a driven browser read. V8 already leaves frames out
of a stack (builtins, frames of another origin); this leaves out the frames of code
compiled for a debugger client, and of code that code compiled with eval, and
`caller` answers null for them as it does for a strict caller.

Which code that is: the two places of the inspector that compile what a client sends
name the script devtools://proteus-evaluate (a page cannot name a script so: it cannot
load from devtools://). Runtime.compileScript keeps the name its client gives it.
The name is what DevTools shows for such a script in its list of scripts, where it
showed none before; frames of a script with its own //# sourceURL still show that.
usage: 0080_code_a_debugger_runs_is_not_the_pages.py <chromium-src-dir>"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
ISOLATE = "v8/src/execution/isolate.cc"
ACCESSORS = "v8/src/builtins/accessors.cc"
RUNTIME_AGENT = "v8/src/inspector/v8-runtime-agent-impl.cc"
DEBUG_EVALUATE = "v8/src/debug/debug-evaluate.cc"
NAME = "devtools://proteus-evaluate"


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


# Whether a function's script, or the script that evaluated it, was compiled for a
# debugger client. The same few lines in the two files that ask, each in its own
# unnamed namespace.
HELPER = (
    "// Proteus: see patch 0080. Whether `maybe_script` was compiled for a debugger\n"
    "// client (Runtime.evaluate, Runtime.callFunctionOn), or evaluated by code that was.\n"
    "bool ProteusFromDevTools(Isolate* isolate, Tagged<Object> maybe_script) {\n"
    "  for (int depth = 0; depth < 16 && IsScript(maybe_script); depth++) {\n"
    "    Tagged<Script> script = Cast<Script>(maybe_script);\n"
    "    if (IsString(script->name()) &&\n"
    "        Cast<String>(script->name())\n"
    "            ->IsEqualTo(std::string_view(\"" + NAME + "\"), isolate)) {\n"
    "      return true;\n"
    "    }\n"
    "    if (!script->has_eval_from_shared()) return false;\n"
    "    maybe_script = script->eval_from_shared()->script();\n"
    "  }\n"
    "  return false;\n"
    "}\n"
)

# The stack: the builder's own test for a frame that is left out.
edit(
    ISOLATE,
    "  bool IsNotHidden(DirectHandle<JSFunction> function) {\n",
    "  bool IsNotHidden(DirectHandle<JSFunction> function) {\n"
    "    // Proteus: see patch 0080.\n"
    "    if (ProteusFromDevTools(isolate_, function->shared()->script())) {\n"
    "      return false;\n"
    "    }\n",
)
edit(
    ISOLATE,
    "class CallSiteBuilder {\n",
    HELPER + "\nclass CallSiteBuilder {\n",
)

# `caller`: null, as for a strict caller.
edit(
    ACCESSORS,
    "namespace {\n"
    "MaybeDirectHandle<JSFunction> FindCaller(Isolate* isolate,\n",
    "namespace {\n" + HELPER + "\n"
    "MaybeDirectHandle<JSFunction> FindCaller(Isolate* isolate,\n",
)
edit(
    ACCESSORS,
    "  if (is_strict(caller->shared()->language_mode())) {\n"
    "    return {};\n"
    "  }\n",
    "  if (is_strict(caller->shared()->language_mode())) {\n"
    "    return {};\n"
    "  }\n"
    "  // Proteus: see patch 0080.\n"
    "  if (ProteusFromDevTools(isolate, caller->shared()->script())) {\n"
    "    return {};\n"
    "  }\n",
)

# The names. Runtime.callFunctionOn:
edit(
    RUNTIME_AGENT,
    '          ->compileScript(scope.context(), "(" + expression + ")", String16())\n',
    '          ->compileScript(scope.context(), "(" + expression + ")",\n'
    '                          String16("' + NAME + '"))  // Proteus: patch 0080\n',
)
# Runtime.evaluate (debug::EvaluateGlobal):
edit(
    DEBUG_EVALUATE,
    "  ScriptDetails script_details(isolate->factory()->empty_string(),\n"
    "                               ScriptOriginOptions(true, true));\n",
    "  // Proteus: see patch 0080. Named, so that its frames are left out of a page's\n"
    "  // stacks.\n"
    "  ScriptDetails script_details(\n"
    '      isolate->factory()->NewStringFromAsciiChecked("' + NAME + '"),\n'
    "      ScriptOriginOptions(true, true));\n",
)
