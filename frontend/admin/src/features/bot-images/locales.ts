import type { Locale } from '../../shared/preferences'

const en = {
  chooseImage: 'Choose image',
  replaceImage: 'Replace image',
  removeImage: 'Remove image',
  currentImage: 'Current image',
  uploadingImage: 'Uploading image…',
  imageType: 'Choose a PNG, JPEG or WebP image.',
  imageSize: 'This image exceeds the upload limit.',
  imageRejected: 'This image is invalid. Choose a static PNG, JPEG or WebP with compatible dimensions.',
  imageUploadFailed: 'The image could not be uploaded. Try again.',
  imageUnavailable: 'This image could not be previewed.',
}

export const botImageCopy = {
  en,
  fa: {
    chooseImage: 'انتخاب تصویر',
    replaceImage: 'تعویض تصویر',
    removeImage: 'حذف تصویر',
    currentImage: 'تصویر فعلی',
    uploadingImage: 'در حال آپلود تصویر…',
    imageType: 'یک تصویر PNG، JPEG یا WebP انتخاب کن.',
    imageSize: 'حجم تصویر از حد مجاز آپلود بیشتر است.',
    imageRejected: 'تصویر معتبر نیست. یک تصویر ثابت PNG، JPEG یا WebP با ابعاد مناسب انتخاب کن.',
    imageUploadFailed: 'آپلود تصویر انجام نشد. دوباره تلاش کن.',
    imageUnavailable: 'پیش‌نمایش این تصویر در دسترس نیست.',
  },
} satisfies Record<Locale, typeof en>
