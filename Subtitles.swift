import AppKit
import SwiftUI
import Foundation

struct Usage: Decodable,Identifiable {
    var id,title:String
    var requests,input,cached,output,unknown,errors:Int
    var usd,reserved:Double
}
struct Entry: Decodable,Identifiable {
    var id,name,kind:String
    var size:Int64
    var last:Double
}
struct Update: Decodable {
    var title,movie,status,device,output,terms:String?
    var choices,profilesText,history:[String]?
    var profiles:[Int]?
    var audio:[Bool]?
    var busy,resume,finished:Bool?
    var days,ahead,missing:Int?
    var progress:Double?
    var stats:[Usage]?
    var entries:[Entry]?
}
class Model: ObservableObject {
    @Published var pendingDays:Int?
    @Published var removals=[String]()
    @Published var confirm=false
    @Published var track=0
    @Published var language=0
    @Published var historyIndex=0
    @Published var days=0
    @Published var tab=0
    @Published var choices=[String]()
    @Published var profiles=[Int]()
    @Published var audio=[Bool]()
    @Published var profilesText=[String]()
    @Published var history=[String]()
    @Published var status="正在连接 VLC…"
    @Published var title="OpenAI Subtitles"
    @Published var movie=""
    @Published var output=""
    @Published var device=""
    @Published var terms=""
    @Published var key=""
    @Published var saveKey=false
    @Published var dual=true
    @Published var gpu=true
    @Published var busy=false
    @Published var resume=false
    @Published var changed=false
    @Published var progress=0.0
    @Published var ahead=0
    @Published var missing=0
    @Published var entries=[Entry]()
    @Published var stats=[Usage]()
    @Published var mode="local"
    @Published var budget=100
    @Published var parallel=3
    @Published var extras=true
    var usesAudio:Bool {audio.indices.contains(track) && audio[track]}
    func send(_ data:[String:Any]){
        guard var message=try? JSONSerialization.data(withJSONObject:data) else {return}
        message.append(10)
        try? FileHandle.standardOutput.write(contentsOf:message)
    }
    func launch(_ method:String){
        if busy {return}
        busy=true
        var data:[String:Any]=["action":"run","mode":method,"dual":dual,"track":track,"language":language,"gpu":gpu,"history":historyIndex]
        if method=="fast" {
            data["parallel"]=parallel
            data["extras"]=extras
        }
        if ["test","roll","full","fast"].contains(method){
            data["key"]=key
            data["saveKey"]=saveKey
            data["budget"]=budget
            key=""
        }
        send(data)
    }
    func receive(_ m:Update){
        if let a=m.title {title=a}
        if let a=m.movie {movie=a}
        if let a=m.choices {choices=a}
        if let a=m.profilesText {profilesText=a}
        if let a=m.profiles {profiles=a;language=a.first ?? 0}
        if let a=m.audio {audio=a}
        if let a=m.status {status=a}
        if let a=m.terms {terms=a;changed=false}
        if let a=m.days {days=a}
        if let a=m.stats {stats=a}
        if let a=m.device {device=a}
        if let a=m.busy {busy=a}
        if let a=m.output {output=a}
        if let a=m.progress {progress=a}
        if let a=m.ahead {ahead=a}
        if let a=m.missing {missing=a}
        if let a=m.resume {resume=a}
        if let a=m.history {history=a;historyIndex=0}
        if let a=m.entries {entries=a}
    }
}
struct SectionCard<Content:View>:View {
    let title:String
    @ViewBuilder var content:Content
    var body:some View{
        VStack(alignment:.leading,spacing:11){
            Text(title).font(.headline)
            content
        }.frame(maxWidth:.infinity,alignment:.leading).padding(15)
        .background(Color(nsColor:.controlBackgroundColor),in:RoundedRectangle(cornerRadius:13))
        .overlay(RoundedRectangle(cornerRadius:13).stroke(.secondary.opacity(0.16)))
    }
}
struct Screen:View {
    @ObservedObject var m:Model
    var accent:Color {Color(red:0.04,green:0.48,blue:0.5)}
    let items=[("字幕","captions.bubble"),("影片词典","book"),("API 用量","chart.bar"),("本地缓存","externaldrive")]
    let modes=[("local","本地试跑"),("test","译 2 分钟"),("roll","实时翻译"),("fast","极速整片"),("source","仅提取原文")]
    var body:some View{
        VStack(spacing:0){
            HStack(spacing:12){
                Image(systemName:"captions.bubble.fill").font(.system(size:23)).foregroundStyle(.white)
                    .frame(width:42,height:42).background(accent,in:RoundedRectangle(cornerRadius:12))
                VStack(alignment:.leading,spacing:4){
                    Text(m.title).font(.title3.bold()).lineLimit(1).truncationMode(.middle)
                    Text("OpenAI Subtitles   /   VLC  0.6.0").font(.caption).foregroundStyle(.secondary)
                }
                Spacer()
                if let u=m.stats.first(where:{$0.id==m.movie}){
                    Text(String(format:"本片约 US$%.4f",u.usd)).font(.callout.monospacedDigit()).foregroundStyle(.secondary)
                }
            }.padding(.horizontal,22).padding(.vertical,15)
            Picker("功能",selection:$m.tab){
                ForEach(items.indices,id:\.self){i in Label(items[i].0,systemImage:items[i].1).tag(i)}
            }.labelsHidden().pickerStyle(.segmented).padding(.horizontal,22).padding(.bottom,12)
            .onChange(of:m.tab){_,t in if t>=2{m.send(["action":"inspect"])}}
            Divider()
            ScrollView{
                VStack(alignment:.leading,spacing:13){
                    switch m.tab {
                    case 1:glossary
                    case 2:usage
                    case 3:cache
                    default:play
                    }
                }.padding(20)
            }
            Divider()
            footer
        }.frame(minWidth:665,idealWidth:710,maxWidth:.infinity,minHeight:550,idealHeight:685,maxHeight:.infinity)
        .tint(accent)
        .alert(m.pendingDays == nil ? "移入废纸篓？" : "启用自动清理？",isPresented:$m.confirm){
            Button("取消",role:.cancel){m.pendingDays=nil;m.removals=[]}
            Button("确认"){
                if let n=m.pendingDays {m.send(["action":"policy","days":n])}
                else {m.send(["action":"cleanup","ids":m.removals])}
                m.pendingDays=nil;m.removals=[]
            }
        } message:{
            Text(m.pendingDays == nil ? "将选中的缓存移入废纸篓。再次生成可能产生费用。已导出的影片字幕不会被清理。" : "以后启动时，会把超过所选天数的缓存和运行记录移入废纸篓。不会清理影片、导出的 SRT、词典或用量记录。")
        }
    }
    @ViewBuilder var play:some View{
        if m.choices.isEmpty {
            ContentUnavailableView("请先在 VLC 打开本地影片",systemImage:"film",description:Text("再打开 OpenAI Subtitles。你也可以查看用量或管理缓存。"))
                .padding(.vertical,20)
        } else {
            SectionCard(title:"字幕来源"){
                Picker("来源",selection:$m.track){
                    ForEach(m.choices.indices,id:\.self){i in Text(m.choices[i]).tag(i)}
                }.onChange(of:m.track){_,v in if m.profiles.indices.contains(v){m.language=m.profiles[v]}}
                if m.usesAudio {
                    Picker("识别",selection:$m.language){
                        ForEach(m.profilesText.indices,id:\.self){i in Text(m.profilesText[i]).tag(i)}
                    }.onChange(of:m.language){_,i in if i != 4 && m.gpu{m.send(["action":"warm"])}}
                    HStack{
                        Toggle("优先使用 GPU",isOn:$m.gpu).disabled(m.language==4)
                            .onChange(of:m.gpu){_,on in m.send(["action":on ? "warm":"cool"])}
                        Spacer()
                        Text(m.language==4 || !m.gpu ? "CPU · INT8":m.device).font(.caption).foregroundStyle(.secondary)
                    }
                }else{Text("直接读取文本和时间轴，跳过语音识别。").font(.caption).foregroundStyle(.secondary)}
                Toggle("显示原文和简体中文",isOn:$m.dual)
            }.disabled(m.busy)
            SectionCard(title:"播放与翻译"){
                Picker("模式",selection:$m.mode){ForEach(modes.indices,id:\.self){i in Text(modes[i].1).tag(modes[i].0)}}
                    .labelsHidden().pickerStyle(.segmented)
                if m.mode=="source"{
                    Text("在本机处理整部影片，保存原文 SRT。已有原文会直接复用，无需密钥。")
                } else if m.mode=="local"{
                    Text("仅在本机提取或识别原文，不读取密钥，不调用 API。")
                } else {
                    HStack {
                        SecureField("OpenAI API Key，留空使用钥匙串",text:$m.key).textFieldStyle(.roundedBorder)
                        Toggle("存入钥匙串",isOn:$m.saveKey)
                    }
                    if m.mode=="fast" {
                        Picker("并行翻译",selection:$m.parallel){
                            ForEach(1...3,id:\.self){n in Text("\(n) 批").tag(n)}
                        }.pickerStyle(.segmented)
                        Toggle("同时保留原文、中文和双语 SRT",isOn:$m.extras)
                        Text("当前播放位置优先。并行批次可能只拿到相邻原文，人名建议加入影片词典。").font(.caption).foregroundStyle(.secondary)
                    }
                    Picker("本片累计预算（预估）", selection:$m.budget) {
                        Text("仅用缓存").tag(0)
                        ForEach([25,50,100,200,500,1000], id:\.self){v in
                            Text(String(format:"US$%.2f", Double(v)/100)).tag(v)
                        }
                    }
                    Text("发送前预留费用，超时会保留预估额。适用于本机同一影片，实际费用以账单为准。").font(.caption).foregroundStyle(.secondary)
                    Text(m.mode=="roll" ? "随进度提前翻译约 120 秒。片段就绪后可以继续播放。" : m.mode=="test" ? "从当前秒开始译 2 分钟。后续整片翻译可复用已完成的条目。" : "处理整部影片。全部译完后保存同名 SRT，保留已有文件。")
                    Text("仅发送对白、最多 8 条上下文和本片词典。OpenAI 按用量计费。").font(.caption).foregroundStyle(.secondary)
                }
                if m.changed && m.mode != "local" && m.mode != "source" {Text("词典尚未保存，请先在影片词典页保存。").foregroundStyle(.orange)}
            }.disabled(m.busy)
            .onChange(of:m.mode){_,_ in m.resume=false}
            if !m.history.isEmpty {
                SectionCard(title:"已有缓存"){
                    HStack{
                        Picker("记录",selection:$m.historyIndex){ForEach(m.history.indices,id:\.self){i in Text(m.history[i]).tag(i)}}.labelsHidden()
                        Button("导出缓存"){m.launch("export")}
                    }
                    Text("仅导出完整字幕，不请求翻译。").font(.caption).foregroundStyle(.secondary)
                }.disabled(m.busy)
            }
        }
        HStack{Button("GPU 与 CPU 本地对照测试"){m.launch("bench")}.disabled(m.busy)
            Text("需要另行安装日语测试样本").foregroundStyle(.secondary).font(.caption)}
    }
    @ViewBuilder var glossary:some View{
        SectionCard(title:"本片人名与术语"){
            Text("每行写一条，例如「佐藤先生 = 佐藤老师」。翻译时会把词典和前文一起发给 OpenAI。")
            TextEditor(text:Binding(get:{m.terms},set:{m.terms=$0;m.changed=true})).font(.body.monospaced()).frame(minHeight:172).padding(6).overlay(RoundedRectangle(cornerRadius:8).stroke(.secondary.opacity(0.35)))
            HStack{Text("\(m.terms.count) / 2500").foregroundStyle(.secondary); Spacer()
                Button("保存本片词典"){m.send(["action":"terms","terms":m.terms])}
                    .disabled(m.terms.count>2500 || !m.changed).buttonStyle(.borderedProminent)}
            Text("变更词典会使用独立缓存，重新翻译可能收费。清空并保存可恢复默认缓存。").font(.caption).foregroundStyle(.secondary)
        }.disabled(m.movie.isEmpty || m.busy)
        if m.movie.isEmpty{Text("打开影片后可编辑本片词典。")}
    }
    @ViewBuilder var usage:some View{
        SectionCard(title:"影片用量"){
            HStack {
                Text(String(format:"合计约 US$%.5f",m.stats.reduce(0){$0+$1.usd})).font(.title2.monospacedDigit())
                Spacer();Text("\(m.stats.count) 部影片").foregroundStyle(.secondary)
            }
            Text("从 v0.5 起按 API 返回的 token 统计。GPT-4.1 mini 每百万输入、缓存输入、输出分别按 US$0.40、0.10、1.60 估算。未确认用量不计入估算，实际以账单为准。").font(.caption).foregroundStyle(.secondary)
        }
        ForEach(m.stats){u in
            SectionCard(title:u.title){
                HStack {Text("\(u.requests) 次请求   ·   \(u.errors) 次异常");Spacer();Text(String(format:"约 US$%.5f",u.usd)).bold()}
                if u.reserved > 0 {Text(String(format:"尚未确认的预留约 US$%.5f",u.reserved)).foregroundStyle(.orange)}
                Text("输入 \(u.input)  ·  其中缓存 \(u.cached)  ·  输出 \(u.output)  ·  用量未知 \(u.unknown) 次").font(.callout.monospacedDigit())
            }
        }
    }
    @ViewBuilder var cache:some View{
        SectionCard(title:"缓存与运行记录"){
            HStack {
                Text(ByteCountFormatter.string(fromByteCount:m.entries.reduce(0){$0+$1.size},countStyle:.file)).font(.title2)
                Spacer()
                Picker("启动时清理",selection:Binding(get:{m.days},set:{n in
                    if n==0{m.send(["action":"policy","days":0])}else{m.pendingDays=n;m.confirm=true}
                })){
                    Text("关闭").tag(0)
                    ForEach([7,30,90],id:\.self){n in Text("超过 \(n) 天").tag(n)}
                }.frame(width:240)
            }
            Text("仅处理本地分段缓存和临时记录，保留模型、用量、密钥和已导出的字幕。").font(.caption).foregroundStyle(.secondary)
            if m.entries.contains(where:{$0.kind=="session"}){
                Button("清理闲置运行记录"){
                    m.removals=m.entries.filter{$0.kind=="session"}.map{$0.id};m.pendingDays=nil;m.confirm=true
                }
            }
        }.disabled(m.busy)
        ForEach(m.entries){r in
            HStack(spacing:12){
                Image(systemName:r.kind=="cache" ? "film" : "clock").foregroundStyle(.secondary)
                VStack(alignment:.leading,spacing:4){
                    Text(r.name).lineLimit(1).truncationMode(.middle)
                    Text("\(String(r.id.suffix(7)))   ·   \(Date(timeIntervalSince1970:r.last).formatted())").font(.caption).foregroundStyle(.secondary)
                }
                Spacer()
                Text(ByteCountFormatter.string(fromByteCount:r.size,countStyle:.file)).monospacedDigit()
                Button{m.removals=[r.id];m.pendingDays=nil;m.confirm=true}label:{Image(systemName:"trash")}.disabled(m.busy).help("移入废纸篓")
            }.padding(.horizontal,4)
            Divider()
        }
    }
    var footer:some View{
        VStack(alignment:.leading,spacing:9){
            if m.busy{ProgressView(value:m.progress).progressViewStyle(.linear)}
            HStack{
                VStack(alignment:.leading,spacing:3){
                    Text(m.status).font(.callout).lineLimit(3).textSelection(.enabled)
                    if m.busy {Text("领先 \(m.ahead) 秒   ·   \(Int(m.progress*100))%   ·   待补译 \(m.missing)").font(.caption.monospacedDigit()).foregroundStyle(.secondary)}
                }
                Spacer()
                if m.output != ""{Button("显示文件"){NSWorkspace.shared.activateFileViewerSelecting([URL(fileURLWithPath:m.output)])}}
                if m.busy {Button("停止"){m.send(["action":"stop"])}}
                else if !m.choices.isEmpty && m.tab==0 {
                    Button(m.resume ? "继续处理" : m.mode=="source" ? "提取原文" : m.mode=="local" ? "本地试跑" : "开始翻译"){m.launch(m.mode)}
                        .buttonStyle(.borderedProminent).controlSize(.large).disabled(m.changed && m.mode != "local" && m.mode != "source")
                }
            }
        }.padding(.horizontal,20).padding(.vertical,14)
    }
}

class AppDelegate:NSObject,NSApplicationDelegate,NSWindowDelegate {
    let model=Model()
    var window:NSWindow!
    func applicationDidFinishLaunching(_ note:Notification){
        window=NSWindow(contentRect:NSRect(x:0,y:0,width:710,height:680),styleMask:[.titled,.closable,.miniaturizable,.resizable],backing:.buffered,defer:false)
        window.title="OpenAI Subtitles 0.6.0"
        window.contentView=NSHostingView(rootView:Screen(m:model))
        window.isReleasedWhenClosed=false;window.delegate=self
        window.center();window.makeKeyAndOrderFront(nil)
        NSApp.activate()
        DispatchQueue.global(qos:.userInitiated).async{
            while let line=readLine(){
                guard let item=try? JSONDecoder().decode(Update.self,from:Data(line.utf8)) else {continue}
                DispatchQueue.main.async{self.model.receive(item)}
            }
            DispatchQueue.main.async{NSApp.terminate(nil)}
        }
    }
    func applicationShouldTerminateAfterLastWindowClosed(_ sender:NSApplication)->Bool{true}
}

@main enum Main {
    static func main(){
        if CommandLine.arguments.count==3 && CommandLine.arguments[1]=="--trash" {
            let url=URL(fileURLWithPath:CommandLine.arguments[2]).standardizedFileURL
            let base=FileManager.default.homeDirectoryForCurrentUser.appendingPathComponent("Library/Application Support/org.videolan.vlc/lua/extensions/OpenAISubs").standardizedFileURL
            let parent=url.deletingLastPathComponent().path
            let name=url.lastPathComponent
            let valid=(parent==base.path+"/cache" && name.range(of:"^[a-f0-9]{24}$",options:.regularExpression) != nil) ||
                      (parent==base.path && name.range(of:"^session-[A-Za-z0-9]{5,24}$",options:.regularExpression) != nil)
            guard valid && url.resolvingSymlinksInPath().path==url.path else{exit(2)}
            do{try FileManager.default.trashItem(at:url,resultingItemURL:nil);exit(0)}catch{exit(1)}
        }
        let app=NSApplication.shared
        let delegate=AppDelegate()
        app.setActivationPolicy(.regular);app.delegate=delegate
        withExtendedLifetime(delegate){ app.run() }
    }
}
