#!/bin/bash
docker stop $CONTAINER_NAME

docker run -d --name $CONTAINER_NAME -p 2717:27017 $IMAGE_TO_BUILD