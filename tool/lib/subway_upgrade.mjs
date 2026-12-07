/** 地铁站内部可玩化：闸机、售票机、便利店、候车设施、通风竖井/检修梯、隧道口 */
export function addSubwayUpgrade(doc, { subway, H, r2, stats }) {
  if (!subway) return;
  const { x, y, floor: zfRaw } = subway;
  if (zfRaw > -100) return;
  const zf = zfRaw;
  const wall = { top: "metal/metalwall003a", side: "metal/metalwall003a", bottom: "TOOLS/TOOLSNODRAW" };
  const dark = { top: "concrete/concretewall007a", side: "concrete/concretewall007a", bottom: "TOOLS/TOOLSNODRAW" };

  // 闸机：两排，留中间通道
  for (const sx of [-1, 1]) {
    for (let i = 0; i < 4; i++) {
      const gx = x + sx * (180 + i * 150), gy = y + 610;
      doc.box(gx - 28, gy - 48, zf, gx + 28, gy + 48, zf + 96, wall);
      doc.entity("prop_dynamic", { model: "models/props_urban/park_meter.mdl", origin: `${r2(gx)} ${r2(gy)} ${r2(zf + 2)}`, angles: `0 ${sx > 0 ? 0 : 180} 0` });
    }
  }
  // 售票机
  for (let i = 0; i < 3; i++) {
    const gx = x - 900 + i * 260, gy = y + 820;
    doc.box(gx - 48, gy - 40, zf, gx + 48, gy + 40, zf + 180, { top: "metal/metalwall003a", side: "metal/metalwall003a", bottom: "TOOLS/TOOLSNODRAW" });
    doc.entity("prop_dynamic", { model: "models/props/cs_office/vending_machine.mdl", origin: `${r2(gx)} ${r2(gy)} ${r2(zf + 2)}`, angles: "0 180 0" });
  }
  // 便利店/商铺
  const shopX = x + 820, shopY = y + 520;
  doc.box(shopX - 360, shopY - 300, zf, shopX + 360, shopY + 300, zf + 16, dark);
  for (const [a, b, c, d] of [
    [shopX - 360, shopY - 300, shopX + 360, shopY - 284],
    [shopX + 344, shopY - 300, shopX + 360, shopY + 300],
  ]) doc.box(a, b, zf, c, d, zf + 280, wall);
  doc.entity("prop_dynamic", { model: "models/props/cs_office/vending_machine.mdl", origin: `${r2(shopX - 200)} ${r2(shopY - 240)} ${r2(zf + 2)}`, angles: "0 0 0" });
  doc.entity("prop_dynamic", { model: "models/props_mall/mall_display_06.mdl", origin: `${r2(shopX + 180)} ${r2(shopY + 100)} ${r2(zf + 2)}`, angles: "0 180 0" });
  doc.entity("light", { origin: `${r2(shopX)} ${r2(shopY)} ${r2(zf + 240)}`, _light: "255 240 210 200", _distance: "600", _lightHDR: "-1 -1 -1 1" });

  // 候车长椅/垃圾桶/广告牌
  for (let i = 0; i < 4; i++) {
    const bx = x - 900 + i * 600, by = y - 760;
    doc.entity("prop_dynamic", { model: "models/props_trainstation/trainstation_bench001.mdl", origin: `${r2(bx)} ${r2(by)} ${r2(zf + 2)}`, angles: "0 0 0" });
  }
  // 【R384】rent_sign 的真实目录是 props_street；props_signs 下不存在，会报模型加载错误
  doc.entity("prop_dynamic", { model: "models/props_street/rent_sign.mdl", origin: `${r2(x - 700)} ${r2(y + 700)} ${r2(zf + 2)}`, angles: "0 90 0" });

  // 通风竖井 + 检修梯：从站厅地面直通地表
  const top = H(x + 1100, y + 700);
  if (top - zf > 160) {
    const vx = x + 1100, vy = y + 700;
    doc.box(vx - 96, vy - 96, zf, vx + 96, vy + 96, zf + 16, dark);
    for (const [a, b, c, d] of [
      [vx - 96, vy - 96, vx + 96, vy - 80],
      [vx - 96, vy + 80, vx + 96, vy + 96],
      [vx - 96, vy - 96, vx - 80, vy + 96],
    ]) doc.box(a, b, zf + 16, c, d, top, wall);
    doc.brushEntity("func_simpleladder", { normal: "1 0 0", team: "0" }, [vx - 8, vy - 64, zf, vx + 8, vy + 64, top - 16], "TOOLS/TOOLSNODRAW");
    doc.entity("prop_static", { model: "models/props_equipment/metalladder002.mdl", origin: `${r2(vx)} ${r2(vy)} ${r2((zf + top) / 2)}`, angles: "0 90 0", skin: "0" });
    stats.subwayVents = (stats.subwayVents || 0) + 1;
    doc.entity("info_target", { targetname: `subway_vent_${stats.subwayVents}`, origin: `${r2(vx)} ${r2(vy)} ${r2(top + 32)}` });
  }

  // 隧道口（站台两端）：加深、加灯、检修走道
  const trackZ = zf - 128;
  for (const sx of [-1, 1]) {
    const tx = x + sx * 1350;
    doc.box(x + sx * 1200, y - 900, trackZ - 80, x + sx * 1900, y - 520, trackZ - 32, dark);
    doc.box(x + sx * 1200, y - 520, trackZ - 80, x + sx * 1900, y - 480, trackZ, dark);
    doc.entity("light", { origin: `${r2(tx)} ${r2(y - 700)} ${r2(trackZ + 80)}`, _light: "255 120 90 160", _distance: "700", _lightHDR: "-1 -1 -1 1" });
  }
  stats.subwayUpgraded = 1;
}



