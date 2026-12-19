// Classifies each clip's sound with Apple's built-in sound classifier
// (SoundAnalysis), so the build can lower the music under talking clips.
// Prints JSON: clip -> [{t: window start s, c: {label: confidence}}] for
// 1.5 s windows (50% overlap), labels above 0.05 only.
//   clang -fobjc-arc -framework Foundation -framework SoundAnalysis -framework AVFoundation \
//     Web/tools/classify_sound.m -o /tmp/classify_sound
//   /tmp/classify_sound Web/assets/video/*.mp4 > Web/tools/sound_labels.json
#import <Foundation/Foundation.h>
#import <SoundAnalysis/SoundAnalysis.h>
#import <AVFoundation/AVFoundation.h>

@interface Collector : NSObject <SNResultsObserving>
@property NSMutableArray *windows;
@end
@implementation Collector
- (instancetype)init { if ((self = [super init])) _windows = [NSMutableArray array]; return self; }
- (void)request:(id<SNRequest>)request didProduceResult:(id<SNResult>)result {
    SNClassificationResult *r = (SNClassificationResult *)result;
    NSMutableDictionary *m = [NSMutableDictionary dictionary];
    for (SNClassification *c in r.classifications) if (c.confidence > 0.05) m[c.identifier] = @(c.confidence);
    [_windows addObject:@{@"t": @(CMTimeGetSeconds(r.timeRange.start)), @"c": m}];
}
@end

int main(int argc, const char *argv[]) {
    @autoreleasepool {
        NSMutableDictionary *out = [NSMutableDictionary dictionary];
        for (int i = 1; i < argc; i++) {
            NSURL *url = [NSURL fileURLWithPath:@(argv[i])];
            NSString *name = url.URLByDeletingPathExtension.lastPathComponent;
            NSError *err = nil;
            SNAudioFileAnalyzer *analyzer = [[SNAudioFileAnalyzer alloc] initWithURL:url error:&err];
            SNClassifySoundRequest *req = [[SNClassifySoundRequest alloc] initWithClassifierIdentifier:SNClassifierIdentifierVersion1 error:&err];
            if (!analyzer || !req) { out[name] = @{@"error": err.localizedDescription ?: @"?"}; continue; }
            req.windowDuration = CMTimeMakeWithSeconds(1.5, 48000);
            req.overlapFactor = 0.5;
            Collector *c = [Collector new];
            if (![analyzer addRequest:req withObserver:c error:&err]) { out[name] = @{@"error": err.localizedDescription}; continue; }
            [analyzer analyze];
            out[name] = c.windows;
        }
        NSData *data = [NSJSONSerialization dataWithJSONObject:out options:NSJSONWritingSortedKeys error:nil];
        [[NSFileHandle fileHandleWithStandardOutput] writeData:data];
    }
    return 0;
}
