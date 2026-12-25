import { chromium } from "playwright";
import { mkdir, writeFile } from "node:fs/promises";
import assert from "node:assert/strict";
const base=new URL(process.argv[2]||"http://127.0.0.1:3010").origin;
const target=new URL(base);
const dir=target.protocol==="https:" ? "../artifacts/browser-"+target.hostname : "../docs/screenshots/release";
const catalogue=JSON.parse(await (await import("node:fs/promises")).readFile("../twiggy_genie_v1/dishes.json","utf8"));
await mkdir(dir,{recursive:true});
const browser=await chromium.launch();
const errors=[], evidence=[];
try{
for(const [width,height] of [[1440,900],[1280,800],[768,1024],[390,844]]){
 const page=await browser.newPage({viewport:{width,height}});
 page.setDefaultTimeout(17000);
 page.on("console",m=>{if(m.type()==="error"||/hydration|hydrated/.test(m.text())) errors.push(m.text().slice(0,180))});
 page.on("pageerror",e=>errors.push(e.message));
 page.on("requestfailed",r=>errors.push([r.url(),r.failure()?.errorText]));
 page.on("response",r=>{if(r.status()>=400) errors.push([r.url(),r.status()])});
 const goto=async(path)=>{
   let r=await page.goto(base+path,{timeout:35000});
   assert.ok(r.ok(),path);await page.waitForLoadState("networkidle");
   if(process.argv.includes("--dev")) await page.waitForTimeout(1300);
   const body=(await r.text()).match(/<body[^>]*>/)?.[0];
   assert.ok(!body.includes("z-index"));
 };
 const snap=async name=>{
    await page.waitForTimeout(350);
    const metrics=await page.evaluate(async()=>{
      await Promise.all([...document.images].map(i=>{i.loading="eager";return i.decode().catch(()=>{})}));
      return {overflow:document.documentElement.scrollWidth-innerWidth,broken:[...document.images].filter(i=>!i.naturalWidth).length,bodyStyle:document.body.getAttribute("style")};
    });
    if(metrics.overflow>1||metrics.broken||metrics.bodyStyle?.includes("z-index"))errors.push({width,name,metrics});
    evidence.push({width,name,...metrics});
    await page.screenshot({path:dir+"/"+width+"-"+name+".png",fullPage:true});
 };
 const button=name=>page.getByRole("button",{name,exact:true}).first();
 const see=async selector=>page.locator(selector).first().waitFor();
 const nav=async (label,path)=>{await page.getByRole("link",{name:label,exact:true}).first().click();await page.waitForURL("**"+path)};
 try{
 await goto("/");await snap("landing");
 if(width===1440){
   const email="qa"+Date.now()+"@example.invalid";
   for(const path of ["/signup","/login"]){
     await goto(path);await page.getByLabel("Email").fill(email);await page.getByLabel("Password").fill("testing-unique-"+width);
     if(path==="/signup")await page.getByLabel("Budget").fill("1600");
     await snap(path.slice(1));await page.locator("form button[type=submit]").click();await page.waitForURL("**/app");await see(".featured-grid .add-dish");await page.waitForTimeout(500);
     if(path==="/signup"){
       await button("Sign out").click();
       await page.waitForURL(base+"/");
       await page.waitForLoadState("networkidle");
     }
   }
 }else await goto("/app");
 await see(".featured-grid .dish-photo");await see(".safety-row");await snap("discover");
 if(process.argv.includes("--dev")){await page.waitForLoadState("networkidle");console.log("dev",width);await page.close();continue}
 await nav("Preferences","/preferences");await page.getByText("Profile loaded").waitFor();await page.getByLabel("Name",{exact:true}).fill("Riya");
 await page.getByRole("combobox",{name:/Diet/}).selectOption("veg");
 await page.getByLabel(/Allergens/).fill("peanut");
 await page.getByLabel(/Budget per order/).fill("1600");
 await page.getByLabel("New default address").fill("Demo Street");await page.getByLabel("Postal code").fill("560001");
 await button("Save preferences").click();await see(".success-note");await snap("preferences");
 await nav("Ask Genie","/ask");await see(".safety-row");await page.getByLabel("Message Genie").fill("Find a vegetarian dosa under 1200 without peanuts");await button("Send").click();
 await page.locator(".chat-messages .add-dish:enabled").first().waitFor({timeout:42000});await snap("ask");
 await page.locator(".chat-messages .add-dish:enabled").first().click();await see(".cart-item");
 const basket=async path=>page.evaluate(async path=>{
   const res=await fetch("/commerce/api/"+path,{headers:{Authorization:"Bearer "+localStorage.getItem("twiggy_token")}});
   if(!res.ok)throw Error("Failed "+path);
   return res.json();
 },path);
 const line=(await basket("cart")).items[0];
 const dish=catalogue.find(d=>d.id===line.dish_id);
 assert.ok(dish && dish.veg_type==="veg" && !dish.allergens.includes("peanut") && /dosa/i.test(dish.name));
 await page.getByLabel("Message Genie").fill("Make it two");
 await button("Send").click();await page.locator(".quantity").getByText("2",{exact:true}).or(page.locator(".quantity").filter({hasText:"2"})).first().waitFor();
 const cart=await basket("cart");
 assert.equal(cart.items[0].quantity,2);
 assert.equal(BigInt(cart.total),2n*BigInt(dish.price)+40n);
 assert.equal((await basket("orders")).length,0);
 await button("Review secure preview").click();await see(".preview-actions");await snap("checkout");assert.equal((await basket("orders")).length,0);await button("Confirm order").click();
 await page.getByText(/Order ORD-.*placed/).first().waitFor();await page.waitForTimeout(400);
 await nav("Orders","/orders");await see(".order-card");await snap("orders");
 await page.getByText("Open live tracking").first().click();await see(".tracking-head");await snap("tracking");
 const [order]=await basket("orders");
 assert.equal(order.total,cart.total);
 const other=await page.request.post(base+"/commerce/api/eval/token",{data:{city:"Pune",diet:"jain",allergens:[]}});
 const headers={Authorization:"Bearer "+(await other.json()).token};
 assert.equal((await page.request.get(base+"/commerce/api/orders/"+order.order_id,{headers})).status(),404);
 assert.equal((await (await page.request.get(base+"/commerce/api/profile",{headers})).json()).city,"Pune");
 assert.equal((await basket("profile")).city,"Bengaluru");
 page.once("dialog",dialog=>dialog.accept());
 await button("Cancel order").click();
 await page.getByRole("heading",{name:"Order cancelled."}).waitFor();
 assert.equal((await basket("orders"))[0].status,"CANCELLED");
 await snap("cancelled");
 await nav("Restaurants","/explore");await see(".restaurant-tile");await snap("restaurants");
 await page.locator(".restaurant-tile").first().click();await see(".menu-title");await snap("menu");
 await nav("MCP Observatory","/developer");await see(".lab details");assert.equal(await page.locator(".lab details").count(),8);await snap("mcp");
 await nav("Trust Lab","/evaluations");await button("Run checks").click();await page.getByText("8 of 8 passed").waitFor();await snap("trust");
 console.log("passed",width);
 }catch(e){console.log(page.url(),(await page.locator("body").innerText()).slice(-650),errors.slice(-5));await snap("failure");throw e}
 finally{await page.close()}
}
}finally{
 await browser.close();
 console.log(JSON.stringify({base,pages:evidence.length,errors:errors.slice(0,10)}));
 await writeFile("../docs/reports/browser-"+(target.port||target.hostname)+".json",JSON.stringify({base,evidence,errors},null,2));
}
assert.equal(errors.length,0);
