#include "check.h"
#include "core/app_root.h"
#include "core/i18n.h"
#include "core/settings.h"
#include "core/toml_file.h"
#include "embedded.h"
#include "engine/text/language.h"
#include <temp_folder.h>

#include <algorithm>
#include <fstream>
#include <string>
#include <vector>

namespace {
std::filesystem::path root;
bool showKeys = false;
} // namespace

// Only substitute the application profile. Use the actual parser, embedded
// resource, language IDs, catalog merging, term resolver and formatter.
namespace bd {
std::filesystem::path AppRootFolder() { return root; }
std::string GetLanguageOverridePath() { return "lang"; }
bool ShowTranslationKeys() { return showKeys; }
} // namespace bd

namespace {
using bd::engine::kLocaleTW;
using bd::engine::kLocaleUS;
using bd::I18N;

std::vector<std::string_view> Fields(std::string_view text) {
  std::vector<std::string_view> fields;
  for (size_t i = 0; i < text.size(); ++i) {
    if (text[i] != '{' && text[i] != '}')
      continue;
    const auto end = text.find('}', i);
    fields.push_back(text.substr(i, end == text.npos ? text.npos : end - i + 1));
    if (end == text.npos)
      break;
    i = end;
  }
  return fields;
}

bool CheckEntries(const toml::table &table, const std::string &prefix, size_t &count) {
  for (const auto &[name, value] : table) {
    if (const auto *child = value.as_table()) {
      const auto key = prefix.empty() ? std::string(name.str())
                                      : prefix + "." + std::string(name.str());
      CHECK(CheckEntries(*child, key, count));
    }
  }
  const auto us = table["us"].value<std::string_view>();
  if (!us)
    return true; // Sections and per-language grammatical overrides.
  const auto tw = table["tw"].value<std::string_view>();
  if (!tw || tw->empty() || Fields(*tw) != Fields(*us) ||
      std::count(tw->begin(), tw->end(), '\n') != std::count(us->begin(), us->end(), '\n')) {
    std::fprintf(stderr, "Missing or incompatible TW entry: %s\n", prefix.c_str());
    return false;
  }
  auto &catalog = I18N::Get();
  CHECK(catalog.HasText(prefix));
  if (us->starts_with("@game:"))
    CHECK(tw->starts_with(us->substr(0, us->find('|') + 1)));
  if (tw->starts_with("@game:")) {
    CHECK(tw->find('|') != tw->npos && tw->find('|') + 1 < tw->size());
    CHECK(catalog.Text(prefix) == tw->substr(tw->find('|') + 1));
  } else {
    CHECK(catalog.Text(prefix) == *tw);
  }
  ++count;
  return true;
}

bool CheckTranslations() {
  auto &catalog = I18N::Get();
  catalog.SetLocale(kLocaleTW);
  const auto table = bd::ParseTOML(bd::Embedded("localization.toml").text(), "catalog");
  CHECK(table);
  size_t count = 0;
  CHECK(CheckEntries(*table, "", count) && count > 0);
  std::printf("Verified %zu Traditional Chinese translations\n", count);
  CHECK(catalog.Text("title.config") == "設定");
  CHECK(catalog.Text("title.exit") == "離開");
  CHECK(catalog.LanguageName("tw") == "繁體中文");
  CHECK(catalog.Fmt("error.graphics.body", "GPU", 42u).ends_with("GPU（0x0000002a）"));
  CHECK(catalog.Fmt("error.startup.outside_install", "遊戲").find("遊戲") != std::string::npos);

  // A pack mounted after the first dialog may predate TW translations.
  const auto pack = root / "pack.toml";
  CHECK(std::ofstream(pack) << "[title]\nexit.us = 'quit'\nexit.tw = '結束'\n");
  catalog.SetContentFinder([&](std::string_view name) {
    return name == "localization.toml" ? pack : std::filesystem::path{};
  });
  CHECK(catalog.Text("title.exit") == "結束");
  CHECK(catalog.Text("title.config") == "設定");
  bool mounted = false;
  catalog.SetGameTermResolver([&](auto file, auto key, u32 locale, auto &text) {
    if (!mounted || file != "cmp_str" || key != "CMP_S0010" || locale != kLocaleTW)
      return false;
    text = "遊戲設定";
    return true;
  });
  CHECK(catalog.Text("title.config") == "設定");
  mounted = true;
  CHECK(catalog.Text("title.config") == "遊戲設定");
  CHECK(std::filesystem::create_directory(root / "lang"));
  CHECK(std::ofstream(root / "lang/localization.toml") << "[title]\nexit.tw = '退出'\n");
  catalog.Reload();
  CHECK(catalog.Text("title.exit") == "退出");
  catalog.SetLocale(kLocaleUS);
  CHECK(catalog.Text("title.exit") == "quit");
  CHECK(catalog.Text("title.config") == "config");
  showKeys = true;
  CHECK(catalog.Text("title.config") == "#title.config");
  catalog.SetContentFinder({});
  catalog.SetGameTermResolver({});
  return true;
}
} // namespace

int main() {
  rex::test::TempFolder folder("reblue_translation_");
  root = folder.path;
  return CheckTranslations() ? 0 : 1;
}
