"""Applies the in-place edit of patch 0081 to a Chromium checkout: each camera a profile
lists is a device of its own, with the sizes that camera has.

A profile whose devices are its own shows a file's picture through one stand-in
camera (patch 0036). Its list could name two cameras (a phone's front and back), but
only the first could be opened: the second had no device behind it, as a camera that
is unplugged. And every camera offered the same sizes, up to 1280 by 720 on a computer
and 1920 by 1080 on a phone, whatever camera the profile named.

The stand-in now makes one device for each camera the profile lists, all showing the
file's picture, so that each can be opened. Each offers the usual sizes up to the
largest its camera gives, from the profile's |width| and |height| for it (without
them, as before). The file's own size is offered only when it is within that.
usage: 0081_a_size_for_each_camera.py <chromium-src-dir>"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
FACTORY = "media/capture/video/file_video_capture_device_factory.cc"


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


edit(
    FACTORY,
    "  devices_info.emplace_back(VideoCaptureDeviceDescriptor(\n"
    "      GetFilePathFromCommandLine().AsUTF8Unsafe(), kFileVideoCaptureDeviceName,\n"
    "      api, control_support));\n"
    "\n"
    "  VideoCaptureFormat capture_format;\n"
    "  if (!FileVideoCaptureDevice::GetVideoCaptureFormat(\n"
    "          GetFilePathFromCommandLine(), &capture_format)) {\n"
    "    std::move(callback).Run({});\n"
    "    return;\n"
    "  }\n"
    "  devices_info.back().supported_formats.push_back(capture_format);\n"
    "  // Proteus: and the other sizes a camera has, which the device makes from\n"
    "  // the file's frames (see FileVideoCaptureDevice::OnCaptureTask).\n"
    "  if (proteus.has_media_devices &&\n"
    "      capture_format.pixel_format == PIXEL_FORMAT_I420) {\n"
    "    static constexpr std::array<std::array<int, 2>, 10> kSizes = {{\n"
    "        {1920, 1080}, {1280, 720}, {960, 540}, {848, 480}, {640, 480},\n"
    "        {640, 360},   {424, 240},  {320, 240}, {320, 180}, {160, 120}}};\n"
    "    const int widest = proteus.mobile ? 1920 : 1280;\n"
    "    for (const auto& size : kSizes) {\n"
    "      const gfx::Size offered(size[0], size[1]);\n"
    "      if (size[0] > widest || offered == capture_format.frame_size) {\n"
    "        continue;\n"
    "      }\n"
    "      VideoCaptureFormat other = capture_format;\n"
    "      other.frame_size = offered;\n"
    "      devices_info.back().supported_formats.push_back(other);\n"
    "    }\n"
    "  }\n",
    "  VideoCaptureFormat capture_format;\n"
    "  if (!FileVideoCaptureDevice::GetVideoCaptureFormat(\n"
    "          GetFilePathFromCommandLine(), &capture_format)) {\n"
    "    std::move(callback).Run({});\n"
    "    return;\n"
    "  }\n"
    "  // Proteus: one device for each camera the profile lists, all showing the\n"
    "  // file's picture, each with the sizes its camera has, which the device makes\n"
    "  // from the file's frames (see FileVideoCaptureDevice::OnCaptureTask).\n"
    "  const std::vector<base::proteus::Config::MediaDevice>& cameras =\n"
    "      proteus.media_devices[1];\n"
    "  const bool sized = proteus.has_media_devices &&\n"
    "                     capture_format.pixel_format == PIXEL_FORMAT_I420;\n"
    "  const size_t count = sized && !cameras.empty() ? cameras.size() : 1;\n"
    "  for (size_t i = 0; i < count; ++i) {\n"
    "    std::string device_id = kFileVideoCaptureDeviceName;\n"
    "    if (i > 0) {\n"
    "      device_id += \"-\" + base::NumberToString(i);\n"
    "    }\n"
    "    devices_info.emplace_back(VideoCaptureDeviceDescriptor(\n"
    "        GetFilePathFromCommandLine().AsUTF8Unsafe(), device_id, api,\n"
    "        control_support));\n"
    "    if (!sized) {\n"
    "      devices_info.back().supported_formats.push_back(capture_format);\n"
    "      continue;\n"
    "    }\n"
    "    static constexpr std::array<std::array<int, 2>, 12> kSizes = {{\n"
    "        {3840, 2160}, {2560, 1440}, {1920, 1080}, {1280, 720},\n"
    "        {960, 540},   {848, 480},   {640, 480},   {640, 360},\n"
    "        {424, 240},   {320, 240},   {320, 180},   {160, 120}}};\n"
    "    int widest = proteus.mobile ? 1920 : 1280;\n"
    "    int highest = proteus.mobile ? 1080 : 720;\n"
    "    if (i < cameras.size() && cameras[i].width > 0) {\n"
    "      widest = cameras[i].width;\n"
    "      highest = cameras[i].height;\n"
    "    }\n"
    "    const gfx::Size& file_size = capture_format.frame_size;\n"
    "    const bool file_fits =\n"
    "        file_size.width() <= widest && file_size.height() <= highest;\n"
    "    if (file_fits) {\n"
    "      devices_info.back().supported_formats.push_back(capture_format);\n"
    "    }\n"
    "    for (const auto& size : kSizes) {\n"
    "      const gfx::Size offered(size[0], size[1]);\n"
    "      if (size[0] > widest || size[1] > highest ||\n"
    "          (file_fits && offered == file_size)) {\n"
    "        continue;\n"
    "      }\n"
    "      VideoCaptureFormat other = capture_format;\n"
    "      other.frame_size = offered;\n"
    "      devices_info.back().supported_formats.push_back(other);\n"
    "    }\n"
    "    // A camera smaller than every usual size still gives its own.\n"
    "    if (devices_info.back().supported_formats.empty()) {\n"
    "      VideoCaptureFormat own = capture_format;\n"
    "      own.frame_size = gfx::Size(widest & ~1, highest & ~1);\n"
    "      devices_info.back().supported_formats.push_back(own);\n"
    "    }\n"
    "  }\n",
)
edit(
    FACTORY,
    '#include "base/proteus/proteus_config.h"\n',
    '#include "base/proteus/proteus_config.h"\n#include "base/strings/string_number_conversions.h"\n',
)
