import { app } from "../../scripts/app.js";
import { api } from "../../scripts/api.js";
app.registerExtension({
    name: "AudioUploadPreview",
    async beforeRegisterNodeDef(nodeType, nodeData, _app) {
        if (nodeData.name !== "UploadAudioOrBase64ToURL") return;
        const origOnNodeCreated = nodeType.prototype.onNodeCreated;
        nodeType.prototype.onNodeCreated = function () {
            origOnNodeCreated?.apply(this, arguments);
            this.__audio = new Audio();
            this.__audioUrl = "";
            this.__audio.addEventListener("error", () => { try { this.__audio.pause(); } catch(e){} });
            // 上传按钮
            this.addWidget("button", "选择音频上传", null, async () => {
                const input = document.createElement("input");
                input.type = "file";
                input.accept = "audio/*";
                input.onchange = async () => {
                    const f = input.files[0];
                    if (!f) return;
                    const body = new FormData();
                    body.append("audio", f, f.name);
                    body.append("type", "input");
                    const resp = await api.fetchApi("/upload/audio", { method: "POST", body });
                    const j = await resp.json();
                    if (j && j.name) {
                        const fileWidget = this.widgets?.find(w => w.name === "file");
                        if (fileWidget) { fileWidget.value = j.name; fileWidget.callback?.(fileWidget.value); }
                        const stWidget = this.widgets?.find(w => w.name === "source_type");
                        if (stWidget && stWidget.value !== "upload") { stWidget.value = "upload"; stWidget.callback?.(stWidget.value); }
                        const url = api.apiURL(`/audio?filename=${encodeURIComponent(j.name)}&type=${j.type || "input"}&subfolder=${j.subfolder || ""}`);
                        this.__audioUrl = url;
                    }
                };
                input.click();
            });
            // 播放/暂停
            this.addWidget("button", "播放/暂停", null, () => {
                if (!this.__audioUrl) return;
                if (this.__audio.paused) {
                    if (this.__audio.src !== this.__audioUrl) this.__audio.src = this.__audioUrl;
                    this.__audio.play();
                } else {
                    this.__audio.pause();
                }
            });
            // 停止
            this.addWidget("button", "停止", null, () => {
                try { this.__audio.pause(); this.__audio.currentTime = 0; } catch(e){}
            });
            // 清理
            const origOnRemoved = nodeType.prototype.onRemoved;
            nodeType.prototype.onRemoved = function () {
                try { this.__audio.pause(); this.__audio.src = ""; this.__audio.load(); } catch(e){}
                origOnRemoved?.call(this);
            };
            // 执行后更新URL
            const origOnExecuted = nodeType.prototype.onExecuted;
            nodeType.prototype.onExecuted = function (message) {
                origOnExecuted?.apply(this, arguments);
                let path = message?.[0] || message?.output?.[0] || message?.url_path || message?.result?.[0];
                let full = message?.[1] || message?.output?.[1] || message?.url_full || message?.result?.[1];
                const url = full || (path ? api.apiURL(path) : "");
                if (url) this.__audioUrl = url;
                this.setDirtyCanvas(true, true);
            };
            // 画时长/进度
            const origOnDrawForeground = nodeType.prototype.onDrawForeground;
            nodeType.prototype.onDrawForeground = function (ctx) {
                origOnDrawForeground?.apply(this, arguments);
                if (this.flags.collapsed) return;
                const fmt = s => {
                    if (!isFinite(s)) return "0:00";
                    const m = Math.floor(s / 60); const sec = Math.floor(s % 60);
                    return `${m}:${sec.toString().padStart(2, "0")}`;
                };
                const cur = this.__audio?.currentTime || 0;
                const dur = this.__audio?.duration || 0;
                ctx.fillStyle = (typeof LiteGraph !== "undefined" ? LiteGraph.NODE_TEXT_COLOR : "#DDD");
                ctx.font = "12px Arial";
                ctx.textAlign = "left";
                ctx.fillText(`${fmt(cur)} / ${fmt(dur)}`, 10, this.size[1] - 12);
            };
        };
    }
});
