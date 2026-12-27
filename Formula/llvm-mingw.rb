class LlvmMingw < Formula
  desc "LLVM-based MinGW-w64 cross-compilation toolchain with UCRT"
  homepage "https://github.com/mstorsjo/llvm-mingw"
  url "https://github.com/mstorsjo/llvm-mingw/releases/download/20261215/llvm-mingw-20261215-ucrt-macos-universal.tar.xz"
  sha256 "b4351e7d29b9b0a706802a29e9006b0c617e06608d8d781d521d463c783bf46c"

  depends_on :macos

  conflicts_with "mingw-w64", because: "both install i686-w64-mingw32- and x86_64-w64-mingw32- tools"

  def install
    # The release is relocatable as unpacked: clang finds its sysroots through its own path and its
    # <triple>.cfg files beside itself, so the tree stays whole, .cfg files in bin included.
    libexec.install Dir["*"]
    # Only the target-prefixed tools go on PATH. The unprefixed clang, clangd, lldb and LLVM tools build
    # for macOS without its SDK and would shadow Apple's. The prefixed wrappers follow symlinks to their
    # own directory, so they run from Homebrew's bin as well.
    bin.install_symlink libexec.glob("bin/*-w64-mingw32*-*")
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

    refute_path_exists bin/"clang"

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
        "#{libexec}/bin/llvm-readobj --file-headers --coff-exports #{dll}",
      )

      assert_match machine, headers
      assert_match "IMAGE_FILE_DLL", headers
      assert_match "probe_pointer_bits", headers
    end
  end
end
