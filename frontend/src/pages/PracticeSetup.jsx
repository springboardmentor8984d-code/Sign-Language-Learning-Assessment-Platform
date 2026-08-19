import { useState } from "react";
import { useNavigate } from "react-router-dom";

import MainLayout from "../layouts/MainLayout";


function PracticeSetup() {


    const navigate = useNavigate();


    const alphabets = [

        "A","B","C","D","E","F",
        "G","H","I","J","K","L",
        "M","N","O","P","Q","R",
        "S","T","U","V","W","X",
        "Y","Z"

    ];



    const [selectedAlphabet, setSelectedAlphabet] = useState("");



    const startPractice = () => {


        if(!selectedAlphabet){


            alert(
                "Please select an alphabet"
            );


            return;


        }



        navigate(
            "/live-practice",
            {

                state: {

                    alphabet: selectedAlphabet

                }

            }
        );


    };



    return (

        <MainLayout>


            <div className="p-6">


                <h1 className="text-3xl font-bold">

                    Sign Language Practice

                </h1>



                <p className="mt-2 text-gray-600">

                    Select an alphabet to start practice

                </p>




                <div className="grid grid-cols-4 md:grid-cols-8 gap-4 mt-8">


                    {

                        alphabets.map(

                            (letter)=>(


                                <button


                                    key={letter}


                                    onClick={()=>
                                        setSelectedAlphabet(letter)
                                    }



                                    className={

                                        `

                                        border
                                        rounded-lg
                                        p-4
                                        text-xl
                                        font-bold


                                        ${
                                            selectedAlphabet === letter

                                            ?

                                            "bg-blue-600 text-white"

                                            :

                                            "bg-white"

                                        }

                                        `

                                    }


                                >

                                    {letter}


                                </button>


                            )

                        )

                    }


                </div>





                <div className="mt-8">


                    <h2 className="text-xl">


                        Selected Alphabet:


                        <span className="font-bold ml-2">


                            {

                                selectedAlphabet

                                ?

                                selectedAlphabet

                                :

                                "None"

                            }


                        </span>


                    </h2>



                </div>






                <button


                    onClick={startPractice}


                    className="

                    mt-6

                    bg-green-600

                    text-white

                    px-8

                    py-3

                    rounded-lg

                    font-bold

                    "


                >

                    Start Practice


                </button>



            </div>


        </MainLayout>


    );


}


export default PracticeSetup;