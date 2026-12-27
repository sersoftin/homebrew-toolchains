class LlvmMingw < Formula
  desc "LLVM-based MinGW-w64 cross-compilation toolchain with UCRT"
  homepage "https://github.com/mstorsjo/llvm-mingw"
  url "https://github.com/mstorsjo/llvm-mingw/releases/download/20261215/llvm-mingw-20261215-ucrt-macos-universal.tar.xz"
  version "20261215"
  sha256 "b4351e7d29b9b0a706802a29e9006b0c617e06608d8d781d521d463c783bf46c"

  depends_on :macos

  keg_only "Avoid conflicts with native LLVM and Apple Clang"

  def install
    prefix.install Dir["*"]
  end

  test do
    %w[
      CPATH
      C_INCLUDE_PATH
      CPLUS_INCLUDE_PATH
      LIBRARY_PATH
      SDKROOT
      MACOSX_DEPLOYMENT_TARGET
    ].each { |name| ENV.delete(name) }

    (testpath/"probe.cpp").write <<~CPP
      #include <string>

      extern "C" __declspec(dllexport)
      int probe_pointer_bits(const char* input) {
        std::string value{input};
        return value.empty() ? 0 : sizeof(void*) * 8;
      }
    CPP

    {
      "i686"   => "IMAGE_FILE_MACHINE_I386",
      "x86_64" => "IMAGE_FILE_MACHINE_AMD64",
    }.each do |arch, machine|
      dll = "probe-#{arch}.dll"

      system bin/"#{arch}-w64-mingw32-clang++",
             "-std=c++23", "-O2", "-shared",
             "probe.cpp", "-o", dll

      headers = shell_output(
        "#{bin}/llvm-readobj --file-headers --coff-exports #{dll}",
      )

      assert_match machine, headers
      assert_match "IMAGE_FILE_DLL", headers
      assert_match "probe_pointer_bits", headers
    end
  end
end
