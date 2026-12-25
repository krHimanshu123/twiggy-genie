import { chromium } from "playwright";
import assert from "node:assert/strict";
import {mkdir,readFile,writeFile} from "node:fs/promises";
const target=new URL(process.argv[2] || "http://127.0.0.1:3011");
const base=target.origin;
const hosted=target.protocol==="https:";
const dir=hosted ? "../artifacts/browser-"+target.hostname : "../docs/screenshots/final";
await mkdir(dir,{recursive:true});
const venues=JSON.parse(await readFile("../twiggy_genie_v1/restaurants.json"));
let restaurantCount=0, entryCount=0, groupedCount=0;
const browser=await chromium.launch();
const seen=new Set(), errors=[];
try{
 const page=await browser.newPage();
 page.on("pageerror",e=>errors.push(e.message));
 page.on("response",r=>{if(r.status()>=400)errors.push(r.status())});
 const cities=[...new Set(venues.map(r=>r.city))];
 for(const city of cities){
   const result=await page.request.post(base+"/commerce/api/eval/token",{data:{city,diet:"nonveg",allergens:[]}});
   const {token}=await result.json();
   await page.goto(base);
   await page.evaluate(t=>localStorage.setItem("twiggy_token",t),token);
   for(const r of venues.filter(r=>r.city===city)){
     restaurantCount++;
     await page.goto(base+"/restaurants/"+r.id);
     await page.locator(".menu-title").waitFor({timeout:15000});
     const items=page.locator(".add-dish");
     assert.ok(await items.count());
     const cards=await page.locator(".explore-dish-grid .dish-card").evaluateAll(nodes=>nodes.map(card=>[
       card.querySelector(".dish-price").textContent,
       card.querySelector(".dish-photo").getAttribute("src")
     ]));
     assert.equal(cards.length,await items.count());
     assert.equal(new Set(cards.map(card=>JSON.stringify(card))).size,cards.length,r.id+" duplicate menu cards");
     assert.equal(await page.locator(".menu-title > span").textContent(),cards.length+" catalogue dishes");
     groupedCount += cards.length;
     const expand=page.getByRole("button",{name:/View all 25 catalogue entries/});
     if(await expand.count()) await expand.click();
     await page.locator(".explore-dish-grid .dish-card").nth(24).waitFor({state:"attached"});
     assert.equal(await items.count(),25);
     entryCount += await items.count();
     const images=await page.evaluate(async()=>{
       const all=[...document.querySelectorAll(".dish-photo")];
       await Promise.all(all.map(i=>{i.loading="eager";return i.decode()}));
       return all.length;
     });
     assert.equal(images,await items.count());
     if(!r.is_open){
       assert.equal(await page.locator(".add-dish:enabled").count(),0);
       assert.equal(await items.first().textContent().then(x=>x.trim()),"Restaurant closed");
       if(!seen.has("closed"))await page.screenshot({path:dir+"/closed.png"});
       seen.add("closed");
     } else seen.add(r.cuisine);
   }
   await page.goto(base+"/explore");
   await page.locator(".restaurant-tile").first().waitFor();
   assert.equal(await page.locator(".restaurant-tile").count(),venues.filter(r=>r.city===city).length);
 }
 assert.equal(seen.size,9);
 assert.deepEqual(errors,[]);
 assert.equal(restaurantCount,120);
 assert.equal(entryCount,3000);
 const report={restaurantCount,entryCount,groupedCount,base,cities,menus:[...seen],closed:venues.filter(r=>!r.is_open).length,errors};
 await writeFile("../docs/reports/catalogue-browser"+(hosted ? "-"+target.hostname : "")+".json",JSON.stringify(report,null,2));
 console.log(report);
}finally{await browser.close()}
