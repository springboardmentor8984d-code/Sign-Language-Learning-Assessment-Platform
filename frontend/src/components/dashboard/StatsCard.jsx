function StatsCard({
    title,
    value,
    color
}) {

    return (

        <div
            className={`rounded-xl shadow-md p-6 text-white ${color}`}
        >

            <h3 className="text-lg font-medium">

                {title}

            </h3>

            <h2 className="text-4xl font-bold mt-3">

                {value}

            </h2>

        </div>

    );

}

export default StatsCard;