import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

/** Cloudinary URLs render inline (open in a new tab) by default. Inserting the
 * `fl_attachment` transformation flag right after `/upload/` makes Cloudinary send
 * `Content-Disposition: attachment`, forcing a real browser download instead. */
export function toDownloadUrl(url: string): string {
  return url.replace("/upload/", "/upload/fl_attachment/");
}

export function isImageType(fileType: string): boolean {
  return fileType.startsWith("image/");
}

export function isVideoType(fileType: string): boolean {
  return fileType.startsWith("video/");
}
