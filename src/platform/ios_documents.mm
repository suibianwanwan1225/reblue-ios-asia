#include "platform/ios_documents.h"
#include "platform/ios_diagnostics.h"

#import <Foundation/Foundation.h>

namespace bd::platform::ios {

LogMode ReadLogMode() {
  @autoreleasepool {
    NSUserDefaults *defaults = [NSUserDefaults standardUserDefaults];
    NSString *level = [defaults stringForKey:@"ReblueLogMode"];
    if ([level isEqualToString:@"off"])
      return LogMode::Off;
    if ([level isEqualToString:@"debug"])
      return LogMode::Detailed;
    return LogMode::Normal;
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

std::filesystem::path TemporaryDirectory() {
  @autoreleasepool {
    const char *path = [NSFileManager defaultManager].temporaryDirectory.fileSystemRepresentation;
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
