import cv2


path = input(

    "Enter image path : "

)

image = cv2.imread(path)


if image is None:

    print(

        "Image not found"

    )

    exit()


height, width, channels = image.shape


print()

print(

    "Height :",

    height

)

print(

    "Width :",

    width

)

print(

    "Channels :",

    channels

)

print(

    "Image Size :",

    image.size

)


cv2.imshow(

    "Image",

    image

)

cv2.waitKey(0)

cv2.destroyAllWindows()