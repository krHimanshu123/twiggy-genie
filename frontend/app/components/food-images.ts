import manifest from "../../public/images/food/manifest.json";

export function normalizeDishName(name:string) {
  return name.toLowerCase().replace(/[^a-z0-9]+/g," ").replace(/\b(regular|small|medium|large|combo|special)\b/g," ").trim().replace(/\s+/g," ");
}
const photos = manifest.filter(item=>item.validated);
export function getFoodImage(name:string) {
  const key=normalizeDishName(name);
  const match = photos.find(x=>x.normalized_dish_name===key) || photos.find(x=>(x.aliases as string[]).includes(key));
  return match && {src:match.local_image_path,kind:match.image_kind,label:match.normalized_dish_name};
}
