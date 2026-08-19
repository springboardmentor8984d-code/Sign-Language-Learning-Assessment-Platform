import { useEffect, useRef } from "react";


function Camera({ onFrame }) {


    const videoRef = useRef(null);

    const streamRef = useRef(null);



    useEffect(() => {


        startCamera();



        return () => {

            stopCamera();

        };


    }, []);




    const startCamera = async () => {


        try {


            const stream = await navigator.mediaDevices.getUserMedia({

                video: {

                    width: 640,

                    height: 480

                },

                audio: false

            });



            streamRef.current = stream;


            if(videoRef.current){


                videoRef.current.srcObject = stream;


            }



        }

        catch(error){


            console.error(

                "Camera Error:",

                error

            );


        }


    };





    const stopCamera = () => {


        if(streamRef.current){


            streamRef.current
            .getTracks()
            .forEach(

                track => track.stop()

            );


        }


    };





    return (


        <div className="flex justify-center">


            <video


                ref={videoRef}


                autoPlay


                playsInline


                className="

                rounded-xl

                shadow-lg

                border

                w-full

                max-w-xl

                "

            />



        </div>


    );


}


export default Camera;