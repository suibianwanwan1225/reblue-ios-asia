#include "platform/ios_documents.h"
#include "platform/ios_diagnostics.h"

#import <Foundation/Foundation.h>

namespace bd::platform::ios {

LogPreferences ReadLogPreferences() {
  @autoreleasepool {
    NSUserDefaults *defaults = [NSUserDefaults standardUserDefaults];
    NSString *level = [defaults stringForKey:@"ReblueLogMode"];
    LogPreferences prefs;
    if ([level isEqualToString:@"off"])
      prefs.mode = LogPreferences::Mode::Off;
    else if ([level isEqualToString:@"debug"])
      prefs.mode = LogPreferences::Mode::Detailed;
    prefs.clear = [defaults boolForKey:@"ReblueClearLogs"];
    if (prefs.clear)
      [defaults setBool:NO forKey:@"ReblueClearLogs"];
    return prefs;
  }
}

std::filesystem::path BundleDirectory() {
  @autoreleasepool {
    const char *path = [NSBundle mainBundle].resourceURL.fileSystemRepresentation;
    return path ? std::filesystem::path(path) : std::filesystem::path{};
  }
}

std::filesystem::path DocumentsDirectory() {
  @autoreleasepool {
    NSURL *url = [[NSFileManager defaultManager]
        URLsForDirectory:NSDocumentDirectory
               inDomains:NSUserDomainMask].firstObject;
    const char *path = url.fileSystemRepresentation;
    return path ? std::filesystem::path(path) : std::filesystem::path{};
  }
}

void ExcludeGameDataFromBackup(const std::filesystem::path &documents) {
  @autoreleasepool {
    for (const char *dir : {"game", "cache", "logs"}) {
      const auto path = documents / dir;
      NSString *name = [NSString stringWithUTF8String:path.c_str()];
      std::error_code ec;
      if (!std::filesystem::is_directory(std::filesystem::symlink_status(path, ec)))
        continue;
      NSURL *url = [NSURL fileURLWithPath:name isDirectory:YES];
      NSError *error = nil;
      if (![url setResourceValue:@YES forKey:NSURLIsExcludedFromBackupKey
                           error:&error])
        NSLog(@"Backup exclusion failed for %s: %@", dir, error);
    }
  }
}

} // namespace bd::platform::ios
