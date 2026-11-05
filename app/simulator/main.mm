// SPDX-License-Identifier: Apache-2.0
// Dedicated E2 App. No guest executor, JIT entitlement or generated executable code.
#import <UIKit/UIKit.h>
#import <Foundation/Foundation.h>
#include <mach-o/dyld.h>
#include <sys/resource.h>
#include <unistd.h>
#include <cstdio>
#include <string>
#include <vector>
int ArtAppleRunProbe(int argc, char** argv);
static NSArray<NSString*>* loadedImages;
void ArtAppleProbeBeforeDestroy() {
  NSMutableArray* images=[NSMutableArray array];
  for(uint32_t i=0;i<_dyld_image_count();++i) {
    const char* name=_dyld_get_image_name(i);
    if(name) [images addObject:[NSString stringWithUTF8String:name]];
  }
  loadedImages=[images copy];
}
@interface ArtLabDelegate : UIResponder <UIApplicationDelegate>
@end
@interface ArtLabSceneDelegate : UIResponder <UIWindowSceneDelegate>
@property(nonatomic,strong) UIWindow* window;
@property(nonatomic,strong) UITextView* status;
@end
@implementation ArtLabDelegate
- (BOOL)application:(UIApplication*)app didFinishLaunchingWithOptions:(NSDictionary*)options {
  return YES;
}
@end
@implementation ArtLabSceneDelegate
- (void)scene:(UIScene*)scene willConnectToSession:(UISceneSession*)session options:(UISceneConnectionOptions*)options {
  if(![scene isKindOfClass:UIWindowScene.class]) return;
  self.window=[[UIWindow alloc] initWithWindowScene:(UIWindowScene*)scene];
  UIViewController* controller=[UIViewController new];
  controller.view.backgroundColor=UIColor.systemBackgroundColor;
  self.status=[[UITextView alloc] initWithFrame:CGRectZero];
  self.status.editable=NO;self.status.font=[UIFont monospacedSystemFontOfSize:14 weight:UIFontWeightRegular];
  self.status.translatesAutoresizingMaskIntoConstraints=NO;
  self.status.text=@"ART on Apple — E2\n\nRunning the genuine shared Java/JNI suite.\nSingle VM · SS moving GC · high heap\nNo JIT · image-less · arm64 Simulator\n\nA build alone is not a pass.";
  [controller.view addSubview:self.status];
  [NSLayoutConstraint activateConstraints:@[
    [self.status.topAnchor constraintEqualToAnchor:controller.view.safeAreaLayoutGuide.topAnchor constant:16],
    [self.status.bottomAnchor constraintEqualToAnchor:controller.view.safeAreaLayoutGuide.bottomAnchor constant:-16],
    [self.status.leadingAnchor constraintEqualToAnchor:controller.view.leadingAnchor constant:16],
    [self.status.trailingAnchor constraintEqualToAnchor:controller.view.trailingAnchor constant:-16]]];
  self.window.rootViewController=controller;[self.window makeKeyAndVisible];
  // One VM per process even if UIKit reconnects the scene. Never recreate ART.
  static dispatch_once_t once;
  dispatch_once(&once, ^{
    NSThread* worker=[[NSThread alloc] initWithTarget:self selector:@selector(runProbe) object:nil];
    worker.name=@"ART E2 runner";worker.stackSize=8*1024*1024;[worker start];
  });
}
- (void)runProbe {
  @autoreleasepool {
    NSString* runId=NSUUID.UUID.UUIDString;
    NSArray* arguments=NSProcessInfo.processInfo.arguments;
    NSUInteger index=[arguments indexOfObject:@"--run-id"];
    if(index!=NSNotFound && index+1<arguments.count) {
      NSUUID* parsed=[[NSUUID alloc] initWithUUIDString:arguments[index+1]];
      if(parsed) runId=parsed.UUIDString;
    }
    NSString* documents=NSSearchPathForDirectoriesInDomains(NSDocumentDirectory,NSUserDomainMask,YES).firstObject;
    NSString* data=[[documents stringByAppendingPathComponent:@"runs"] stringByAppendingPathComponent:runId];
    NSFileManager* fm=NSFileManager.defaultManager;
    NSError* error=nil;
    if(![fm createDirectoryAtPath:data withIntermediateDirectories:YES attributes:nil error:&error]) {
      dispatch_async(dispatch_get_main_queue(), ^{self.status.text=[NSString stringWithFormat:@"E2 FAIL: %@",error];});return;
    }
    NSString* log=[data stringByAppendingPathComponent:@"run.log"];
    FILE* stream=std::fopen(log.fileSystemRepresentation,"w");
    if(!stream) return;
    dup2(fileno(stream),STDOUT_FILENO);dup2(fileno(stream),STDERR_FILENO);std::fclose(stream);
    setvbuf(stdout,nullptr,_IONBF,0);setvbuf(stderr,nullptr,_IONBF,0);
    rlimit limit{0,0};setrlimit(RLIMIT_CORE,&limit);
    NSString* root=NSBundle.mainBundle.bundlePath;
    NSString* inputs=[root stringByAppendingPathComponent:@"runtime-inputs"];
    NSString* libs=[root stringByAppendingPathComponent:@"Frameworks"];
    for(NSString* sub in @[@"system",@"android-data",@"image-less"]) {
      if(![fm createDirectoryAtPath:[data stringByAppendingPathComponent:sub] withIntermediateDirectories:YES attributes:nil error:&error]) return;
    }
    NSDictionary* environment=@{
      @"ANDROID_ROOT":[data stringByAppendingPathComponent:@"system"],
      @"ANDROID_DATA":[data stringByAppendingPathComponent:@"android-data"],
      @"ANDROID_ART_ROOT":[inputs stringByAppendingPathComponent:@"apex/com.android.art"],
      @"ANDROID_I18N_ROOT":[inputs stringByAppendingPathComponent:@"apex/com.android.i18n"],
      @"ANDROID_TZDATA_ROOT":[inputs stringByAppendingPathComponent:@"apex/com.android.tzdata"]};
    for(NSString* key in environment) setenv(key.UTF8String,[environment[key] fileSystemRepresentation],1);
    chdir(data.fileSystemRepresentation);
    NSMutableArray<NSString*>* jars=[NSMutableArray array];
    for(NSString* name in @[@"core-oj",@"core-libart",@"okhttp",@"bouncycastle",@"apache-xml"])
      [jars addObject:[inputs stringByAppendingFormat:@"/apex/com.android.art/javalib/%@.jar",name]];
    [jars addObject:[inputs stringByAppendingPathComponent:@"apex/com.android.i18n/javalib/core-icu4j.jar"]];
    [jars addObject:[inputs stringByAppendingPathComponent:@"apex/com.android.conscrypt/javalib/conscrypt.jar"]];
    NSArray<NSString*>* vmOptions=@[
      [@"-Xbootclasspath:" stringByAppendingString:[jars componentsJoinedByString:@":"]],
      [@"-Ximage:" stringByAppendingString:[data stringByAppendingPathComponent:@"image-less/boot.art"]],
      @"-Xnoimage-dex2oat",@"-Xint",@"-Xusejit:false",@"-Xuseprofiledjit:false",
      @"-Xgc:SS",@"-Xms16m",@"-Xmx128m",@"-Xcheck:jni",
      [@"-Djava.library.path=" stringByAppendingString:libs],
      [@"-Djava.class.path=" stringByAppendingString:[root stringByAppendingPathComponent:@"E0Probe.dex"]]];
    NSDictionary* start=@{@"run_id":runId,@"bundle":root,@"options":vmOptions,@"state":@"started",@"page_size":@(getpagesize())};
    [[NSJSONSerialization dataWithJSONObject:start options:NSJSONWritingPrettyPrinted error:nil]
       writeToFile:[data stringByAppendingPathComponent:@"start.json"] atomically:YES];
    std::vector<std::string> strings{"artlab"};
    for(NSString* option in vmOptions) strings.emplace_back(option.UTF8String);
    std::vector<char*> argv;for(auto& s:strings) argv.push_back(s.data());
    std::printf("ART_APPLE_E2_BEGIN run=%s bundle=%s\n",runId.UTF8String,root.UTF8String);
    int result=ArtAppleRunProbe(static_cast<int>(argv.size()),argv.data());
    std::fflush(stdout);std::fflush(stderr);
    NSDictionary* receipt=@{@"run_id":runId,@"bundle":root,@"options":vmOptions,
       @"state":@"completed",@"return_code":@(result),@"probe_pass":@(result==0),
       @"page_size":@(getpagesize()),@"loaded_images":loadedImages ?: @[]};
    [[NSJSONSerialization dataWithJSONObject:receipt options:NSJSONWritingPrettyPrinted error:nil]
       writeToFile:[data stringByAppendingPathComponent:@"result.json"] atomically:YES];
    NSString* output=[NSString stringWithContentsOfFile:log encoding:NSUTF8StringEncoding error:nil] ?: @"No log";
    dispatch_async(dispatch_get_main_queue(), ^{
      self.status.text=[NSString stringWithFormat:@"ART on Apple — E2 %@\n\nSingle VM · SS moving GC · high heap\nNo JIT · image-less · arm64 Simulator\n\nRun: %@\n\n%@", result==0 ? @"PASS" : @"FAIL",runId,output];
      self.status.textColor=result==0 ? UIColor.labelColor : UIColor.systemRedColor;
    });
  }
}
@end
int main(int argc,char** argv) {
  @autoreleasepool { return UIApplicationMain(argc,argv,nil,NSStringFromClass(ArtLabDelegate.class)); }
}
