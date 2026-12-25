// Import reviewed four-by-four contact sheets, preserving existing source PNGs.
import sharp from "sharp";
import fs from "node:fs/promises";
const root="public/images/food/";
const file=root+"manifest.json";
const manifest=JSON.parse(await fs.readFile(file,"utf8"));
const names=[["aloo paratha","bhel puri","butter chicken","chettinad chicken","chicken kathi roll","chilli paneer","chocolate brownie","chole bhature","crab masala","dal makhani","egg biryani","egg fried rice","fish fry","grilled chicken bowl","hyderabadi chicken biryani","kadai paneer"],["kung pao chicken","lemon rice","millet khichdi","mutton biryani","paneer biryani","paneer tikka salad","peanut chikki","prawn curry","quinoa salad","rogan josh","sprouts chaat","vada pav","veg hakka noodles","veg manchurian","veg thali coastal","mysore masala dosa"]];
for (const [n,path] of process.argv.slice(2).entries()){
  const {width,height}=await sharp(path).metadata();
  for(const [i,name] of names[n].entries()){
    if(manifest.some(x=>x.normalized_dish_name===name)) continue;
    const fn=name.replaceAll(" ","-")+".webp";
    const left=Math.round(width*(i%4)/4)+5,top=Math.round(height*Math.floor(i/4)/4)+5;
    await sharp(path).extract({left,top,width:Math.floor(width/4)-10,height:Math.floor(height/4)-10}).webp({quality:91}).toFile(root+fn);
    manifest.push({normalized_dish_name:name,aliases:[],local_image_path:"/images/food/"+fn,original_source:"OpenAI built-in image generation",license_or_provenance:"Generated for Twiggy Genie, sheet "+(n+1)+", cell "+(i+1),representative:false,image_kind:"dish-specific"});
  }
}
for(const row of manifest){
  row.aliases=row.aliases.filter(a=>!manifest.some(x=>x.normalized_dish_name===a));
  if(row.local_image_path.endsWith(".png")){
    const path=row.local_image_path.replace(".png",".webp");
    await sharp("public"+row.local_image_path).resize({width:900,withoutEnlargement:true}).webp({quality:85}).toFile("public"+path);
    row.local_image_path=path;
  }
  const data=await sharp("public"+row.local_image_path).stats();
  row.validated=data.channels.length>=3;
}
await fs.writeFile(file,JSON.stringify(manifest,null,2)+"\n");
