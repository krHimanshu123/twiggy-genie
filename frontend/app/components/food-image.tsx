"use client";
import {useState} from "react";
import {getFoodImage} from "./food-images";

export default function FoodImage({name,className="mini-photo",priority=false}:{name:string;className?:string;priority?:boolean}){
  const image=getFoodImage(name);
  const [broken,setBroken]=useState("");
  if(!image || broken===image.src) return null;
  return <img className={className} src={image.src} loading={priority?"eager":"lazy"} decoding="async" alt={name+" · illustrative food image"} onError={()=>setBroken(image.src)}/>;
}
