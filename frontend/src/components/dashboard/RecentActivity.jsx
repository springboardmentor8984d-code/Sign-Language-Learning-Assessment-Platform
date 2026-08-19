function RecentActivity() {

    const activities = [

        "Completed Lesson A",

        "Practiced Letter B",

        "Accuracy improved"

    ];

    return (

        <div className="bg-white rounded-xl shadow-md p-6">

            <h2 className="text-xl font-bold mb-5">

                Recent Activity

            </h2>

            <ul className="space-y-3">

                {activities.map((item, index) => (

                    <li
                        key={index}
                        className="border-b pb-2"
                    >

                        {item}

                    </li>

                ))}

            </ul>

        </div>

    );

}

export default RecentActivity;