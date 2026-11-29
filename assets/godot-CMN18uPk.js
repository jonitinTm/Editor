const u=e=>'"'+e.replace(/\\/g,"\\\\").replace(/"/g,'\\"').replace(/\n/g,"\\n")+'"',_=e=>e.replace(/[.:@/"%]/g,"_").trim()||"Nodo",$=e=>Number.isInteger(e)?e.toFixed(1):String(+e.toFixed(4));function y(e,r,t){const c=r.map((o,s)=>`[sub_resource type="AtlasTexture" id="AtlasTexture_${s}"]
atlas = ExtResource("1_img")
region = Rect2(${o.x}, ${o.y}, ${o.w}, ${o.h})
`),i=(t.length?t:[{name:"default",from:0,to:r.length-1,loop:!0}]).map(o=>{const s=[];for(let l=Math.max(0,o.from);l<=Math.min(r.length-1,o.to);l++)s.push(l);const n=new Map;s.forEach(l=>n.set(r[l].delay,(n.get(r[l].delay)??0)+1));const a=[...n.entries()].sort((l,p)=>p[1]-l[1]||l[0]-p[0])[0]?.[0]||100;return`{
"frames": [${s.map(l=>`{
"duration": ${$(Math.max(.01,r[l].delay/a))},
"texture": SubResource("AtlasTexture_${l}")
}`).join(", ")}],
"loop": ${o.loop},
"name": &${u(o.name)},
"speed": ${$(1e3/a)}
}`});return`[gd_resource type="SpriteFrames" load_steps=${r.length+2} format=3]

[ext_resource type="Texture2D" path=${u(e)} id="1_img"]

${c.join(`
`)}
[resource]
animations = [${i.join(", ")}]
`}function f(e,r,t,c){return`[gd_scene load_steps=2 format=3]

[ext_resource type="SpriteFrames" path=${u(r)} id="1_sf"]

[node name=${u(_(e))} type="AnimatedSprite2D"]
${c?`texture_filter = 1
`:""}sprite_frames = ExtResource("1_sf")
animation = &${u(t)}
autoplay = ${u(t)}
`}function d(e,r){const t=[],c=e.layers[r].data;for(let i=0;i<e.rows;i++)for(let o=0;o<e.cols;o++){const s=c[i*e.cols+o];s==null||s<0||s>=e.count||t.push(i<<16|o&65535|0,0|s%e.tsCols<<16|0,Math.floor(s/e.tsCols))}return t}function g(e,r,t,c){const i=new Set;t.layers.forEach(n=>n.data.forEach(a=>{a>=0&&a<t.count&&i.add(a)}));const o=[...i].sort((n,a)=>n-a).map(n=>`${n%t.tsCols}:${Math.floor(n/t.tsCols)}/0 = 0`).join(`
`),s=t.layers.map((n,a)=>`layer_${a}/name = ${u(n.name)}
${n.visible===!1?`layer_${a}/enabled = false
`:""}layer_${a}/tile_data = PackedInt32Array(${d(t,a).join(", ")})`).join(`
`);return`[gd_scene load_steps=4 format=3]

[ext_resource type="Texture2D" path=${u(r)} id="1_ts"]

[sub_resource type="TileSetAtlasSource" id="TileSetAtlasSource_1"]
texture = ExtResource("1_ts")
texture_region_size = Vector2i(${t.tile}, ${t.tile})
${o}${o?`
`:""}
[sub_resource type="TileSet" id="TileSet_1"]
tile_size = Vector2i(${t.tile}, ${t.tile})
sources/0 = SubResource("TileSetAtlasSource_1")

[node name=${u(_(e))} type="TileMap"]
${c?`texture_filter = 1
`:""}tile_set = SubResource("TileSet_1")
format = 2
${s}
`}export{_ as nodeName,y as spriteFramesTres,f as spriteSceneTscn,d as tileData,g as tileMapTscn};
