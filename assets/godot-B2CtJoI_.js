const i=e=>'"'+e.replace(/\\/g,"\\\\").replace(/"/g,'\\"').replace(/\n/g,"\\n")+'"',_=e=>e.replace(/[.:@/"%]/g,"_").trim()||"Nodo",$=e=>Number.isInteger(e)?e.toFixed(1):String(+e.toFixed(4));function f(e,r,t){const u=r.map((o,n)=>`[sub_resource type="AtlasTexture" id="AtlasTexture_${n}"]
atlas = ExtResource("1_img")
region = Rect2(${o.x}, ${o.y}, ${o.w}, ${o.h})
`),s=(t.length?t:[{name:"default",from:0,to:r.length-1,loop:!0}]).map(o=>{const n=[];for(let c=Math.max(0,o.from);c<=Math.min(r.length-1,o.to);c++)n.push(c);const a=new Map;n.forEach(c=>a.set(r[c].delay,(a.get(r[c].delay)??0)+1));const l=[...a.entries()].sort((c,p)=>p[1]-c[1]||c[0]-p[0])[0]?.[0]||100;return`{
"frames": [${n.map(c=>`{
"duration": ${$(Math.max(.01,r[c].delay/l))},
"texture": SubResource("AtlasTexture_${c}")
}`).join(", ")}],
"loop": ${o.loop},
"name": &${i(o.name)},
"speed": ${$(1e3/l)}
}`});return`[gd_resource type="SpriteFrames" load_steps=${r.length+2} format=3]

[ext_resource type="Texture2D" path=${i(e)} id="1_img"]

${u.join(`
`)}
[resource]
animations = [${s.join(", ")}]
`}function y(e,r,t,u,s){const o=s?`centered = false
offset = Vector2(${$(-s.x)}, ${$(-s.y)})
`:"";return`[gd_scene load_steps=2 format=3]

[ext_resource type="SpriteFrames" path=${i(r)} id="1_sf"]

[node name=${i(_(e))} type="AnimatedSprite2D"]
${u?`texture_filter = 1
`:""}sprite_frames = ExtResource("1_sf")
animation = &${i(t)}
autoplay = ${i(t)}
${o}`}function d(e,r){const t=[],u=e.layers[r].data;for(let s=0;s<e.rows;s++)for(let o=0;o<e.cols;o++){const n=u[s*e.cols+o];n==null||n<0||n>=e.count||t.push(s<<16|o&65535|0,0|n%e.tsCols<<16|0,Math.floor(n/e.tsCols))}return t}function g(e,r,t,u){const s=new Set;t.layers.forEach(a=>a.data.forEach(l=>{l>=0&&l<t.count&&s.add(l)}));const o=[...s].sort((a,l)=>a-l).map(a=>`${a%t.tsCols}:${Math.floor(a/t.tsCols)}/0 = 0`).join(`
`),n=t.layers.map((a,l)=>`layer_${l}/name = ${i(a.name)}
${a.visible===!1?`layer_${l}/enabled = false
`:""}layer_${l}/tile_data = PackedInt32Array(${d(t,l).join(", ")})`).join(`
`);return`[gd_scene load_steps=4 format=3]

[ext_resource type="Texture2D" path=${i(r)} id="1_ts"]

[sub_resource type="TileSetAtlasSource" id="TileSetAtlasSource_1"]
texture = ExtResource("1_ts")
texture_region_size = Vector2i(${t.tile}, ${t.tile})
${o}${o?`
`:""}
[sub_resource type="TileSet" id="TileSet_1"]
tile_size = Vector2i(${t.tile}, ${t.tile})
sources/0 = SubResource("TileSetAtlasSource_1")

[node name=${i(_(e))} type="TileMap"]
${u?`texture_filter = 1
`:""}tile_set = SubResource("TileSet_1")
format = 2
${n}
`}export{_ as nodeName,f as spriteFramesTres,y as spriteSceneTscn,d as tileData,g as tileMapTscn};
