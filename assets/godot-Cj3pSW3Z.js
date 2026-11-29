const i=e=>'"'+e.replace(/\\/g,"\\\\").replace(/"/g,'\\"').replace(/\n/g,"\\n")+'"',_=e=>e.replace(/[.:@/"%]/g,"_").trim()||"Nodo",$=e=>Number.isInteger(e)?e.toFixed(1):String(+e.toFixed(4));function x(e,n,o){const u=n.map((t,l)=>`[sub_resource type="AtlasTexture" id="AtlasTexture_${l}"]
atlas = ExtResource("1_img")
region = Rect2(${t.x}, ${t.y}, ${t.w}, ${t.h})
`),a=(o.length?o:[{name:"default",from:0,to:n.length-1,loop:!0}]).map(t=>{const l=[];for(let c=Math.max(0,t.from);c<=Math.min(n.length-1,t.to);c++)l.push(c);const r=new Map;l.forEach(c=>r.set(n[c].delay,(r.get(n[c].delay)??0)+1));const s=[...r.entries()].sort((c,p)=>p[1]-c[1]||c[0]-p[0])[0]?.[0]||100;return`{
"frames": [${l.map(c=>`{
"duration": ${$(Math.max(.01,n[c].delay/s))},
"texture": SubResource("AtlasTexture_${c}")
}`).join(", ")}],
"loop": ${t.loop},
"name": &${i(t.name)},
"speed": ${$(1e3/s)}
}`});return`[gd_resource type="SpriteFrames" load_steps=${n.length+2} format=3]

[ext_resource type="Texture2D" path=${i(e)} id="1_img"]

${u.join(`
`)}
[resource]
animations = [${a.join(", ")}]
`}function y(e,n,o,u,a){const t=a?`centered = false
offset = Vector2(${$(-a.x)}, ${$(-a.y)})
`:"";return`[gd_scene load_steps=2 format=3]

[ext_resource type="SpriteFrames" path=${i(n)} id="1_sf"]

[node name=${i(_(e))} type="AnimatedSprite2D"]
${u?`texture_filter = 1
`:""}sprite_frames = ExtResource("1_sf")
animation = &${i(o)}
autoplay = ${i(o)}
${t}`}function d(e,n){const o=[],u=e.layers[n].data;for(let a=0;a<e.rows;a++)for(let t=0;t<e.cols;t++){const l=u[a*e.cols+t];if(l==null||l<0||l>=e.count)continue;const r=e.layers[n].flip?.[a*e.cols+t]??0,s=(r&1?4096:0)|(r&2?8192:0)|(r&4?16384:0);o.push(a<<16|t&65535|0,0|l%e.tsCols<<16|0,Math.floor(l/e.tsCols)|s<<16)}return o}function g(e,n,o,u){const a=new Set;o.layers.forEach(r=>r.data.forEach(s=>{s>=0&&s<o.count&&a.add(s)}));const t=[...a].sort((r,s)=>r-s).map(r=>`${r%o.tsCols}:${Math.floor(r/o.tsCols)}/0 = 0`).join(`
`),l=o.layers.map((r,s)=>`layer_${s}/name = ${i(r.name)}
${r.visible===!1?`layer_${s}/enabled = false
`:""}layer_${s}/tile_data = PackedInt32Array(${d(o,s).join(", ")})`).join(`
`);return`[gd_scene load_steps=4 format=3]

[ext_resource type="Texture2D" path=${i(n)} id="1_ts"]

[sub_resource type="TileSetAtlasSource" id="TileSetAtlasSource_1"]
texture = ExtResource("1_ts")
texture_region_size = Vector2i(${o.tile}, ${o.tile})
${t}${t?`
`:""}
[sub_resource type="TileSet" id="TileSet_1"]
tile_size = Vector2i(${o.tile}, ${o.tile})
sources/0 = SubResource("TileSetAtlasSource_1")

[node name=${i(_(e))} type="TileMap"]
${u?`texture_filter = 1
`:""}tile_set = SubResource("TileSet_1")
format = 2
${l}
`}export{_ as nodeName,x as spriteFramesTres,y as spriteSceneTscn,d as tileData,g as tileMapTscn};
