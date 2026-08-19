import { Link } from "react-router-dom";



function QuickActions() {


    return (


        <div className="bg-white rounded-xl shadow-md p-6">



            <h2 className="text-xl font-bold mb-5">

                Quick Actions

            </h2>




            <div className="flex gap-4">



                <Link

                    to="/practice-setup"


                    className="

                    bg-blue-600

                    text-white

                    px-5

                    py-3

                    rounded-lg

                    "

                >

                    Start Practice


                </Link>





                <Link

                    to="/lessons"


                    className="

                    bg-green-600

                    text-white

                    px-5

                    py-3

                    rounded-lg

                    "

                >

                    View Lessons


                </Link>



            </div>




        </div>


    );


}


export default QuickActions;