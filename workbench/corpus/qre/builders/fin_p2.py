"""QRE-FIN-A part: Economic & Social Development - demographic trends, gender and social justice,
national income measurement, multiculturalism, poverty and employment, sustainable development,
urbanisation and migration."""

S3 = ["1 and 2 only", "2 and 3 only", "1 and 3 only", "1, 2 and 3"]


def stm(key):
    return key, [x for x in S3 if x != key]


def add_all(k):
    # ================= Demographic trends =================
    k.mt("fawa-demographic-trends")
    k.f("The total dependency ratio compares the combined population of which age groups with the working-age population (15-64 years)?",
        "0-14 years and 65 years and above",
        ["15-24 years and 55-64 years", "0-5 years and 80 years and above", "18-35 years and 50-64 years"],
        "The dependency ratio divides the population aged 0-14 and 65 and above by the population aged 15-64. It indicates how many dependants each hundred working-age people support.",
        trap="The working-age band 15-64 is the denominator, not part of the dependants.")
    k.f("A total fertility rate (TFR) of about how many children per woman is generally treated as the replacement level of fertility?",
        "2.1", ["1.5", "3.0", "2.8"],
        "A TFR of about 2.1 lets each generation replace itself in the long run. The extra 0.1 above two allows for children who die before adulthood and for slightly more male births.")
    k.f("The term 'demographic dividend' refers to the growth potential that arises when a country has:",
        "A rising share of working-age people", ["A rising share of elderly people", "A falling literacy rate", "A rising infant mortality rate"],
        "A demographic dividend is the economic growth potential created when the working-age share of the population grows relative to dependants. It must be realised through jobs, skills and health.")
    k.f("Total fertility rate (TFR) is the average number of children a woman would bear over her:",
        "Reproductive lifespan", ["First five years of marriage", "Working years in employment", "Lifetime after age 35"],
        "TFR sums age-specific fertility rates across the reproductive ages, conventionally 15-49. It shows the number of children a woman would have if she experienced those rates throughout that span.")
    k.f("In the Census of India, the sex ratio is expressed as the number of:",
        "Females per 1,000 males", ["Males per 1,000 females", "Females per 100 persons", "Births per 1,000 females"],
        "Indian Census practice states the sex ratio as females per thousand males. Many international sources use males per hundred females instead, which is a common source of confusion.")
    k.f("In the first stage of the demographic transition model, a population typically shows:",
        "High birth and high death rates", ["High birth and low death rates", "Low birth and low death rates", "Low birth and high death rates"],
        "The first stage is a pre-industrial phase in which both birth and death rates are high, so population grows slowly. Death rates fall first in the second stage, triggering rapid growth.")
    key, wr = stm("1 and 2 only")
    k.o("Consider the following statements about the demographic transition model:\n1. In the second stage, death rates fall while birth rates stay high, so population grows rapidly.\n2. In the final stage, both birth and death rates are low and population growth stabilises.\n3. The transition normally begins with a fall in birth rates before death rates decline.\nWhich of the statements given above is/are correct?",
        key, wr,
        "Mortality falls first because of better food, sanitation and medicine, while fertility falls later, which is why stage two has fast growth. Statement 3 reverses this sequence and is incorrect.")
    k.o("A country has 300 million people aged 0-14, 600 million aged 15-64 and 100 million aged 65 and above. What is its total dependency ratio?",
        "66.7", ["40.0", "50.0", "60.0"],
        "Total dependency ratio = (300 + 100) / 600 x 100 = 66.7. Only the 0-14 and 65-plus groups count as dependants.", lv="L2")
    key, wr = stm("2 and 3 only")
    k.o("Consider the following statements about the demographic dividend:\n1. The dividend accrues automatically once the working-age share rises, whatever the employment situation.\n2. Its realisation depends on investment in health, education and skills.\n3. It arises when the working-age population grows faster than the dependent population.\nWhich of the statements given above is/are correct?",
        key, wr,
        "The demographic dividend is only a window of opportunity created by a favourable age structure. Without productive employment and human-capital investment it may not materialise, so statement 1 is wrong.")
    k.o("A country's TFR has fallen below replacement level, yet its population keeps growing for several decades. This is best explained by:",
        "Population momentum", ["Demographic dividend", "Malthusian trap", "Rising dependency ratio"],
        "Population momentum arises because a large cohort of young people is still entering the reproductive ages. Even with below-replacement fertility, births exceed deaths until the age structure adjusts.")
    key, wr = "1, 2 and 3", ["1 and 2 only", "2 and 3 only", "1 only"]
    k.o("Consider the following statements about the history of the Census in India:\n1. The first, non-synchronous, Census was conducted around 1872.\n2. The first synchronous Census was held in 1881.\n3. 1921 is called the 'year of the great divide' because population grew continuously after it.\nWhich of the statements given above is/are correct?",
        key, wr,
        "The Census of 1872 was not synchronous, while 1881 saw the first synchronous all-India enumeration. Population fell between 1911 and 1921 and has risen in every Census since, hence the term 'great divide' for 1921.",
        doubt=(1, "Historical dates 1872/1881/1921 are standard textbook facts but should be confirmed against Census of India history notes."))
    k.o("Replacement-level fertility is set slightly above 2.0 children per woman mainly to allow for:",
        "Mortality and sex ratio at birth", ["International migration flows", "Rising life expectancy", "A later age at marriage"],
        "Some girls die before reaching reproductive age and slightly more boys than girls are born. A TFR of about 2.1 compensates for both so that each woman is replaced by one surviving daughter.",
        lv="L2")

    # ================= Gender issues and social justice =================
    k.mt("fawa-gender-issues-and-social-justice")
    k.f("The Equal Remuneration Act, which required equal pay for men and women for the same work or work of a similar nature, was enacted in:",
        "1976", ["1961", "1986", "2005"],
        "The Equal Remuneration Act was passed in 1976 to give effect to the equal-pay principle in Article 39(d). Its provisions have since been carried into the Code on Wages, 2019.",
        basis="Equal Remuneration Act, 1976",
        doubt=(1, "Act subsumed by the Code on Wages, 2019; enactment year itself is static."))
    k.f("The Maternity Benefit Act, which regulates the employment of women for certain periods before and after childbirth, was enacted in:",
        "1961", ["1948", "1976", "2005"],
        "The Maternity Benefit Act dates from 1961 and provides paid maternity leave and related benefits. The leave period has been amended over time, so only the enactment year is a settled fact.",
        basis="Maternity Benefit Act, 1961")
    k.f("The Protection of Women from Domestic Violence Act was enacted in which year?",
        "2005", ["1995", "2013", "1961"],
        "Parliament passed the Protection of Women from Domestic Violence Act in 2005 and it came into force in 2006. It provides mainly civil remedies such as protection and residence orders.",
        basis="Protection of Women from Domestic Violence Act, 2005")
    k.f("Under the Sexual Harassment of Women at Workplace (Prevention, Prohibition and Redressal) Act, 2013, an employer must constitute an Internal Committee at each office or unit having at least:",
        "10 workers", ["5 workers", "20 workers", "50 workers"],
        "Section 4 requires an Internal Committee wherever ten or more workers are employed. Complaints from smaller establishments go to the Local Committee set up by the District Officer.",
        basis="Sexual Harassment of Women at Workplace (Prevention, Prohibition and Redressal) Act, 2013, s. 4",
        doubt=(1, "Section number and ten-worker threshold should be confirmed against the bare Act."))
    k.f("Which Article of the Constitution abolishes untouchability and forbids its practice in any form?",
        "Article 17", ["Article 14", "Article 15", "Article 18"],
        "Article 17 abolishes untouchability and makes enforcing any disability arising from it an offence punishable by law. Article 18 deals with the abolition of titles.",
        basis="Constitution of India, Article 17")
    k.f("Article 243D provides that the seats reserved for women in every Panchayat shall be not less than:",
        "One-third", ["One-fourth", "One-half", "Two-fifths"],
        "Article 243D(3) reserves not less than one-third of the directly elected seats in every Panchayat for women. Several states have raised this to one-half through their own laws, but the constitutional floor is one-third.",
        basis="Constitution of India, Article 243D")
    key, wr = stm("1 and 3 only")
    k.o("Consider the following statements:\n1. Article 39(d) directs the State to secure equal pay for equal work for both men and women.\n2. Article 39 confers a fundamental right enforceable directly in court.\n3. Article 46 directs the State to promote the educational and economic interests of Scheduled Castes, Scheduled Tribes and other weaker sections.\nWhich of the statements given above is/are correct?",
        key, wr,
        "Articles 39 and 46 are Directive Principles of State Policy in Part IV, which are not enforceable by courts under Article 37. Statements 1 and 3 correctly state their content.",
        basis="Constitution of India, Articles 37, 39 and 46")
    k.o("Which Article of the Constitution prohibits traffic in human beings and begar or other similar forms of forced labour?",
        ("Article 23"), [("Article 24", "bars employment of children below 14 in factories, mines and hazardous work"),
                         ("Article 21", "protects life and personal liberty"), ("Article 19", "guarantees six freedoms to citizens")],
        "Article 23 prohibits trafficking and forced labour, and any contravention is an offence punishable by law. Article 24 separately addresses hazardous child labour.",
        basis="Constitution of India, Article 23", lv="L2")
    key, wr = stm("1 and 2 only")
    k.o("Consider the following statements about the Protection of Women from Domestic Violence Act, 2005:\n1. Its definition of domestic violence covers economic abuse.\n2. It protects women in a relationship in the nature of marriage, not only legally wedded wives.\n3. It provides only criminal punishment and no civil reliefs such as residence orders.\nWhich of the statements given above is/are correct?",
        key, wr,
        "The Act defines domestic violence to include physical, sexual, verbal, emotional and economic abuse and covers any domestic relationship, including live-in relationships in the nature of marriage. It is chiefly a civil law offering protection, residence, monetary and custody orders, so statement 3 is wrong.",
        basis="Protection of Women from Domestic Violence Act, 2005, ss. 2-3 and 19",
        doubt=(2, "Section references for definitions and residence orders cited from memory."))
    key, wr = stm("1 and 2 only")
    k.o("Consider the following statements:\n1. Article 243T provides for reservation of seats for women in Municipalities.\n2. Seats for Scheduled Castes and Scheduled Tribes in a Panchayat are reserved in proportion to their population in that area.\n3. Seats reserved for women in Panchayats must remain fixed to the same constituencies permanently.\nWhich of the statements given above is/are correct?",
        key, wr,
        "Articles 243D and 243T reserve seats for women and for SCs and STs in proportion to population in Panchayats and Municipalities respectively. Reserved seats are allotted by rotation to different constituencies, so statement 3 is wrong.",
        basis="Constitution of India, Articles 243D and 243T")
    k.o("The constitutional basis that allows the State to make special provisions for women and children, despite the bar on sex-based discrimination, is:",
        "Article 15(3)", ["Article 14", "Article 16(4)", "Article 19(1)"],
        "Article 15(1) bars discrimination on grounds including sex, but Article 15(3) expressly permits special provisions for women and children. Article 16(4) concerns reservation in public posts for backward classes.",
        basis="Constitution of India, Article 15(3)")
    k.o("The doctrine of reasonable classification, which permits the State to treat persons who are not similarly placed differently, is usually traced to which part of Article 14?",
        "Equal protection of the laws", ["Equality before the law", "Equality of opportunity in employment", "Prohibition of sex discrimination"],
        "Equal protection of the laws means like should be treated alike, which permits classification based on an intelligible differentia with a rational nexus to the object. Equality before the law is the negative concept of no special privilege.",
        basis="Constitution of India, Article 14", lv="L4",
        doubt=(2, "Textbooks commonly attribute reasonable classification to the equal-protection limb; courts apply it to Article 14 as a whole."))

    # ================= Measurement of growth =================
    k.mt("fawa-measurement-of-growth-national-income")
    k.f("Gross National Product (GNP) is equal to Gross Domestic Product (GDP) plus:",
        "Net factor income from abroad", ["Net indirect taxes on products", "Consumption of fixed capital", "Net exports of goods and services"],
        "GNP adds net factor income from abroad to GDP, so it measures income earned by a country's normal residents wherever they produce. GDP measures production within the domestic territory.")
    k.f("Net National Product (NNP) is obtained from GNP by deducting:",
        "Depreciation", ["Net indirect taxes", "Subsidies", "Net factor income from abroad"],
        "NNP = GNP minus depreciation, also called consumption of fixed capital. It reflects output after allowing for wear and tear of capital goods.")
    k.f("Per capita income of a country is calculated by dividing its national income by its:",
        "Total population", ["Working population", "Number of households", "Labour force"],
        "Per capita income is national income divided by total population. It shows average income per person, not how income is distributed.")
    k.f("GDP measured at constant (base-year) prices is known as:",
        "Real GDP", ["Nominal GDP", "Potential GDP", "Per capita GDP"],
        "Valuing output at the prices of a fixed base year removes the effect of price changes. Real GDP therefore tracks changes in the volume of output.")
    k.f("The GDP deflator is calculated as:",
        "Nominal GDP / Real GDP x 100", ["Real GDP / Nominal GDP x 100", "Nominal GDP - Real GDP", "Real GDP / Population x 100"],
        "The GDP deflator is the ratio of GDP at current prices to GDP at constant prices, multiplied by 100. It covers all goods and services produced, unlike a consumer price index.")
    k.f("GDP at factor cost is obtained from GDP at market prices by:",
        "Subtracting net indirect taxes", ["Adding net indirect taxes", "Subtracting depreciation", "Subtracting net factor income"],
        "Market prices include indirect taxes and exclude subsidies. Deducting net indirect taxes (indirect taxes minus subsidies) gives the value at factor cost.", lv="L2")
    key, wr = stm("1 and 2 only")
    k.o("Consider the following statements about valuation in national accounts:\n1. GVA at basic prices = GVA at factor cost + production taxes - production subsidies.\n2. GDP at market prices = GVA at basic prices + product taxes - product subsidies.\n3. Land revenue is an example of a product tax.\nWhich of the statements given above is/are correct?",
        key, wr,
        "Production taxes such as land revenue, stamp duty and professional tax are levied regardless of output volume, whereas product taxes such as GST are levied per unit of product. Basic prices include net production taxes; market prices further include net product taxes.",
        doubt=(1, "Classification of land revenue as a production tax follows the CSO/NSO presentation of the 2011-12 series."))
    k.o("In a year, an economy's nominal GDP is 220 and its real GDP is 200. What is the GDP deflator?",
        "110", ["90.9", "120", "100"],
        "GDP deflator = 220 / 200 x 100 = 110. It implies the general price level is 10 per cent above the base year.", lv="L2")
    k.o("In conventional national accounting, the term 'national income' refers to:",
        "NNP at factor cost", ["GDP at market prices", "GNP at market prices", "NDP at factor cost"],
        "National income is the net value of factor incomes earned by normal residents, which equals NNP at factor cost. It is net of depreciation and indirect taxes and includes net factor income from abroad.")
    k.o("A farmer sells wheat worth 100 to a miller, the miller sells flour worth 150 to a baker, and the baker sells bread worth 200 to consumers. With no other activity, how much do these transactions add to GDP?",
        "200", ["450", "350", "150"],
        "Only the final good, bread worth 200, is counted, which equals the sum of value added (100 + 50 + 50). Adding all sales would double count intermediate goods.", lv="L2")
    key, wr = stm("1 and 2 only")
    k.o("Consider the following statements about what is counted in GDP:\n1. Old-age pensions paid by the government are excluded because they are transfer payments.\n2. The imputed rent of owner-occupied housing is included.\n3. The full sale value of a second-hand car is included in the year of resale.\nWhich of the statements given above is/are correct?",
        key, wr,
        "Transfer payments do not correspond to production in the period, while imputed rent captures the housing service owners provide to themselves. Second-hand goods were counted when first produced, so only any dealer commission is included.")
    k.o("Statisticians periodically revise the base year of national accounts series mainly to:",
        "Reflect structural change", ["Raise the reported growth rate", "Remove the effect of inflation", "Align with the fiscal calendar"],
        "A newer base year updates weights, the product basket and data sources so that estimates reflect the economy's structure. Removing inflation is done by using constant prices, not by changing the base year as such.")

    # ================= Multiculturalism =================
    k.mt("fawa-multiculturalism")
    k.f("Which Article grants religious and linguistic minorities the right to establish and administer educational institutions of their choice?",
        "Article 30", ["Article 29", "Article 25", "Article 32"],
        "Article 30(1) gives all minorities, whether based on religion or language, the right to establish and administer educational institutions. Article 29 protects the cultural and educational interests of any section of citizens.",
        basis="Constitution of India, Article 30")
    k.f("Article 29(1) protects the right of any section of citizens to conserve its distinct:",
        "Language, script or culture", ["Caste, creed or clan", "Property, trade or occupation", "Dress, diet or customs"],
        "Article 29(1) lets any section of citizens with a distinct language, script or culture conserve it. The right is not limited to minorities.",
        basis="Constitution of India, Article 29")
    k.f("Article 350A of the Constitution relates to:",
        "Instruction in the mother tongue at primary stage", ["Appointment of the Special Officer for minorities", "Official language of the Union", "Language of the Supreme Court"],
        "Article 350A asks every State and local authority to provide facilities for instruction in the mother tongue at the primary stage for children of linguistic minority groups. Article 350B provides for the Special Officer.",
        basis="Constitution of India, Article 350A")
    k.f("Which constitutional provision creates the office of the Special Officer for Linguistic Minorities?",
        "Article 350B", ["Article 350A", "Article 343", "Article 338"],
        "Article 350B provides for a Special Officer for Linguistic Minorities, appointed by the President, to investigate matters relating to their safeguards. Article 338 concerns the National Commission for Scheduled Castes.",
        basis="Constitution of India, Article 350B")
    k.f("The Eighth Schedule of the Constitution deals with:",
        "Languages", ["Anti-defection law", "Union and State Lists", "Tribal area administration"],
        "The Eighth Schedule lists the languages recognised for purposes such as the development of Hindi under Article 351. The Tenth Schedule covers anti-defection and the Seventh Schedule the legislative lists.",
        basis="Constitution of India, Eighth Schedule")
    k.f("The 'salad bowl' metaphor for a multicultural society suggests that cultural groups:",
        "Coexist yet keep distinct identities", ["Merge into one uniform culture", "Live in complete isolation", "Adopt the majority culture entirely"],
        "In a salad bowl the ingredients stay distinct while forming a whole, just as groups retain their identities within one society. The 'melting pot' image, by contrast, implies blending into a single culture.")
    key, wr = stm("1 and 3 only")
    k.o("Consider the following statements:\n1. Article 29(1) is available to any section of citizens having a distinct language, script or culture.\n2. Article 30 protects only religious minorities and not linguistic minorities.\n3. Article 29(2) bars denial of admission to a State-maintained or State-aided institution on grounds only of religion, race, caste or language.\nWhich of the statements given above is/are correct?",
        key, wr,
        "Article 30(1) expressly covers minorities 'based on religion or language', so statement 2 is wrong. Statements 1 and 3 correctly describe Article 29.",
        basis="Constitution of India, Articles 29 and 30")
    key, wr = "1, 2 and 3", ["1 and 2 only", "2 and 3 only", "1 only"]
    k.o("Consider the following statements about the Special Officer for Linguistic Minorities:\n1. The officer is appointed by the President.\n2. The officer's reports are laid before each House of Parliament and sent to the State Governments concerned.\n3. The provision was inserted by the Constitution (Seventh Amendment) Act, 1956.\nWhich of the statements given above is/are correct?",
        key, wr,
        "Article 350B, inserted along with Article 350A by the Seventh Amendment of 1956, provides for a presidential appointee who reports to the President. The President causes the reports to be laid before Parliament and sent to the States concerned.",
        basis="Constitution of India, Article 350B",
        doubt=(1, "Seventh Amendment as the source of Articles 350A/350B should be confirmed."))
    k.o("The fundamental duty to value and preserve the rich heritage of the country's composite culture is found in:",
        "Article 51A", ["Article 48A", "Article 49", "Article 29"],
        "Article 51A(f) lists this as a fundamental duty of every citizen. Article 49 directs the State to protect monuments, and Article 48A concerns the environment.",
        basis="Constitution of India, Article 51A(f)", lv="L2")
    k.o("A government requires immigrant communities to give up their own languages and customs and adopt those of the majority. This policy reflects:",
        "Assimilation", ["Multiculturalism", "Cultural pluralism", "Secularism"],
        "Assimilation expects minorities to absorb the dominant culture and shed their own. Multiculturalism and cultural pluralism instead accept and protect the coexistence of distinct cultures.", lv="L2")
    key, wr = stm("1 and 2 only")
    k.o("Consider the following statements:\n1. Under Article 343, the official language of the Union is Hindi in Devanagari script.\n2. Under Article 345, a State Legislature may adopt one or more languages in use in the State for its official purposes.\n3. Every language in the Eighth Schedule automatically becomes an official language of every State.\nWhich of the statements given above is/are correct?",
        key, wr,
        "Articles 343 and 345 deal with the official languages of the Union and the States respectively. Inclusion in the Eighth Schedule does not by itself make a language official in any State, so statement 3 is wrong.",
        basis="Constitution of India, Articles 343 and 345")
    k.o("The States Reorganisation Commission, whose report led to the reorganisation of States largely along linguistic lines in 1956, was chaired by:",
        "Fazl Ali", ["S. K. Dhar", "K. M. Panikkar", "H. N. Kunzru"],
        "The Commission was headed by Justice Fazl Ali, with Panikkar and Kunzru as members. Its report formed the basis of the States Reorganisation Act, 1956.",
        basis="States Reorganisation Act, 1956", lv="L2",
        doubt=(1, "Panikkar and Kunzru were members, so they are deliberately tricky distractors; chair is well established."))

    # ================= Poverty alleviation and employment generation =================
    k.mt("fawa-poverty-alleviation-and-employment")
    k.f("The Mahatma Gandhi National Rural Employment Guarantee Act guarantees each rural household at least how many days of wage employment in a financial year?",
        "100 days", ["50 days", "150 days", "200 days"],
        "The Act guarantees at least one hundred days of unskilled manual wage employment per rural household in a financial year. States may provide more days from their own resources.",
        basis="Mahatma Gandhi National Rural Employment Guarantee Act, 2005, s. 3")
    k.f("The National Rural Employment Guarantee Act, later renamed after Mahatma Gandhi, was enacted in:",
        "2005", ["2001", "2009", "1999"],
        "The Act was passed in 2005 and its implementation began in 2006 in selected districts. The words 'Mahatma Gandhi' were added to its name in 2009.",
        basis="Mahatma Gandhi National Rural Employment Guarantee Act, 2005")
    k.f("A poverty measure based on a fixed minimum consumption basket, irrespective of other people's incomes, measures:",
        "Absolute poverty", ["Relative poverty", "Income inequality", "Transient poverty"],
        "Absolute poverty compares a household's consumption with a fixed poverty line. Relative poverty compares it with others in society, such as a share of median income.")
    k.f("The global Multidimensional Poverty Index (MPI) covers which three dimensions?",
        "Health, education, living standards", ["Income, employment, consumption", "Health, income, social security", "Education, wages, access to credit"],
        "The MPI developed by UNDP and the Oxford Poverty and Human Development Initiative measures deprivations in health, education and standard of living. Income is not one of its dimensions.")
    k.f("The head-count ratio as a measure of poverty shows the:",
        "Share of population below poverty line", ["Average income gap of the poor", "Number of households owning land", "Income distribution among the poor"],
        "The head-count ratio is the proportion of the population whose income or consumption falls below the poverty line. It does not show how far below the line the poor are.")
    k.f("Under MGNREGA, if a registered applicant is not given work within how many days of applying, a daily unemployment allowance becomes payable?",
        "15 days", ["7 days", "30 days", "45 days"],
        "Work must be provided within fifteen days of the application or of the date from which work is sought. Otherwise the applicant is entitled to an unemployment allowance.",
        basis="Mahatma Gandhi National Rural Employment Guarantee Act, 2005, s. 7", lv="L2",
        doubt=(1, "Section number for the unemployment allowance cited from memory."))
    key, wr = stm("1 and 2 only")
    k.o("Consider the following statements about poverty estimation in India:\n1. The Tendulkar Expert Group used a common poverty line basket, earlier applied to urban areas, for both rural and urban areas.\n2. The Tendulkar Expert Group moved away from calorie norms as the anchor of the poverty line.\n3. The Rangarajan Expert Group simply reverted to the Lakdawala methodology without change.\nWhich of the statements given above is/are correct?",
        key, wr,
        "Tendulkar anchored both rural and urban lines to the urban poverty line basket and dropped calorie intake as the anchor, also adding health and education spending. Rangarajan built fresh baskets with calorie, protein and fat norms, so statement 3 is wrong.",
        doubt=(2, "Methodological details of Tendulkar (2009) and Rangarajan (2014) summarised from standard accounts."))
    key, wr = stm("1 and 3 only")
    k.o("Consider the following statements about the Rangarajan Expert Group on poverty measurement:\n1. It considered protein and fat requirements in addition to calories.\n2. It used a single common consumption basket for rural and urban areas.\n3. It was set up after public debate over the poverty line derived from the Tendulkar method.\nWhich of the statements given above is/are correct?",
        key, wr,
        "Rangarajan drew separate rural and urban poverty line baskets covering food needs (calories, protein, fat) and normative non-food spending. It was constituted in 2012 after controversy over the Tendulkar-based lines.",
        doubt=(2, "Year of constitution (2012) and basket design recalled from secondary sources."))
    key, wr = stm("1 and 2 only")
    k.o("Consider the following statements about MGNREGA:\n1. Work is provided on demand to adult members of rural households willing to do unskilled manual work.\n2. Priority is given to women so that at least one-third of beneficiaries are women.\n3. Use of contractors and labour-displacing machinery is encouraged to speed up works.\nWhich of the statements given above is/are correct?",
        key, wr,
        "The scheme is demand-driven and Schedule II requires that at least one-third of beneficiaries be women. Contractors are prohibited and machinery that displaces labour is to be avoided, so statement 3 is wrong.",
        basis="Mahatma Gandhi National Rural Employment Guarantee Act, 2005, Schedule II",
        doubt=(2, "Schedule II paragraph references not checked against the bare Act."))
    k.o("Under the Alkire-Foster method used in the global MPI, a person is identified as multidimensionally poor when deprived in at least:",
        "One-third of weighted indicators", ["One-half of weighted indicators", "One-fourth of weighted indicators", "Two-thirds of weighted indicators"],
        "The global MPI uses a cut-off of one-third of the weighted indicators to identify the poor. Those deprived in 20 to 33 per cent are classed as vulnerable to poverty.",
        doubt=(1, "Cut-off is the global MPI standard; national adaptations may differ."))
    k.o("In agriculture, when withdrawing some workers from a family farm leaves total output unchanged, the situation is called:",
        "Disguised unemployment", ["Frictional unemployment", "Structural unemployment", "Cyclical unemployment"],
        "Disguised unemployment exists when more people work than are needed, so the marginal productivity of the extra workers is zero. It is common in Indian agriculture.", lv="L2")
    key, wr = "1, 2 and 3", ["1 and 2 only", "2 and 3 only", "1 only"]
    k.o("Consider the following statements about poverty measures:\n1. The head-count ratio does not change when an already poor person becomes poorer.\n2. The poverty gap index reflects the average shortfall of income from the poverty line.\n3. The squared poverty gap gives more weight to the poorest and so captures the severity of poverty.\nWhich of the statements given above is/are correct?",
        key, wr,
        "The head-count ratio captures only incidence, the poverty gap captures depth and the squared poverty gap captures severity. These are the Foster-Greer-Thorbecke family of measures.", lv="L4")

    # ================= Sustainable development and environmental issues =================
    k.mt("fawa-sustainable-development-and-environmental")
    k.f("The widely used definition of sustainable development as development that meets the needs of the present without compromising the ability of future generations to meet their own needs comes from the:",
        "Brundtland Report", ["Stern Review", "Club of Rome report", "Rio Declaration"],
        "The definition appears in 'Our Common Future', the 1987 report of the World Commission on Environment and Development chaired by Gro Harlem Brundtland.")
    k.f("How many Sustainable Development Goals form part of the 2030 Agenda adopted by the United Nations in 2015?",
        "17", ["8", "12", "21"],
        "The 2030 Agenda for Sustainable Development contains 17 goals and 169 targets. It succeeded the eight Millennium Development Goals.")
    k.f("The Environment (Protection) Act, enacted after the Bhopal gas tragedy, was passed in:",
        "1986", ["1972", "1980", "1991"],
        "The Environment (Protection) Act was passed in 1986 as umbrella legislation empowering the Central Government to protect and improve the environment.",
        basis="Environment (Protection) Act, 1986")
    k.f("The Wildlife (Protection) Act, which provides for protected areas and schedules of protected species, was enacted in:",
        "1972", ["1980", "1986", "2002"],
        "The Wildlife (Protection) Act dates from 1972. The Forest (Conservation) Act followed in 1980.",
        basis="Wildlife (Protection) Act, 1972")
    k.f("The Kyoto Protocol is chiefly associated with:",
        "Greenhouse gas emission cuts", ["Protection of the ozone layer", "Trade in endangered species", "Conservation of wetlands"],
        "The Kyoto Protocol set binding greenhouse gas reduction targets for developed countries under the UNFCCC. The ozone layer, endangered species and wetlands fall under the Montreal Protocol, CITES and the Ramsar Convention.")
    k.f("One carbon credit generally represents the reduction or removal of:",
        "One tonne of CO2 equivalent", ["One kilogram of CO2", "One hundred tonnes of CO2", "One barrel of oil equivalent"],
        "A carbon credit is a tradable certificate equal to one tonne of carbon dioxide or its equivalent in other greenhouse gases. Entities that cut emissions below their obligation can sell credits.")
    key, wr = stm("1 and 2 only")
    k.o("Consider the following statements about the Paris Agreement:\n1. Each party prepares and communicates its own nationally determined contribution.\n2. It aims to hold global warming well below 2 degrees Celsius above pre-industrial levels and to pursue 1.5 degrees.\n3. Like the Kyoto Protocol, it imposes top-down binding emission targets only on developed countries.\nWhich of the statements given above is/are correct?",
        key, wr,
        "The Paris Agreement of 2015 relies on bottom-up nationally determined contributions from all parties. The top-down binding targets limited to developed countries were a feature of Kyoto, so statement 3 is wrong.")
    k.o("Which of the following is NOT a flexibility mechanism under the Kyoto Protocol?",
        "Green Climate Fund", ["Clean Development Mechanism", "Joint Implementation", "International Emissions Trading"],
        "Kyoto's three market mechanisms are the Clean Development Mechanism, Joint Implementation and International Emissions Trading. The Green Climate Fund is a separate financing body established under the UNFCCC.", lv="L2")
    key, wr = stm("1 and 2 only")
    k.o("Consider the following statements about the Forest Rights Act, 2006:\n1. It recognises both individual and community forest rights.\n2. The Gram Sabha is the authority to initiate the process of determining forest rights.\n3. It applies only to Scheduled Tribes and not to other traditional forest dwellers.\nWhich of the statements given above is/are correct?",
        key, wr,
        "The Act covers forest-dwelling Scheduled Tribes and other traditional forest dwellers, so statement 3 is wrong. Section 6 makes the Gram Sabha the starting point for claims.",
        basis="Scheduled Tribes and Other Traditional Forest Dwellers (Recognition of Forest Rights) Act, 2006, s. 6",
        doubt=(1, "Section 6 as the Gram Sabha provision cited from memory."))
    k.o("Parliament enacted the Environment (Protection) Act, 1986 drawing on Article 253, which relates to:",
        "Implementing international agreements", ["Protection of forests and wildlife", "Concurrent List legislation", "Residuary legislative powers"],
        "Article 253 lets Parliament legislate for any part of India to implement treaties and decisions of international conferences. The Act gave effect to decisions of the 1972 Stockholm Conference.",
        basis="Constitution of India, Article 253", lv="L4",
        doubt=(1, "Link of the 1986 Act to Article 253 and Stockholm is stated in its preamble; confirm wording."))
    k.o("Which measure adjusts conventional GDP for the depletion of natural resources and environmental degradation?",
        "Green GDP", ["Real GDP", "Potential GDP", "GDP deflator"],
        "Green GDP subtracts the cost of resource depletion and environmental damage from conventional GDP. It tries to show whether growth is sustainable.", lv="L2")
    key, wr = "1, 2 and 3", ["1 and 2 only", "2 and 3 only", "1 only"]
    k.o("Consider the following statements:\n1. Article 48A directs the State to protect and improve the environment and safeguard forests and wildlife.\n2. Article 51A(g) makes it a fundamental duty of every citizen to protect the natural environment.\n3. Both provisions were inserted by the Constitution (Forty-second Amendment) Act, 1976.\nWhich of the statements given above is/are correct?",
        key, wr,
        "The Forty-second Amendment added Article 48A to the Directive Principles and created Part IVA on fundamental duties, including Article 51A(g). Together they give environmental protection a constitutional footing.",
        basis="Constitution of India, Articles 48A and 51A(g)")

    # ================= Urbanisation and migration =================
    k.mt("fawa-urbanisation-and-migration")
    k.f("Under Census of India criteria, a census town must have a population density of at least:",
        "400 persons per sq km", ["250 persons per sq km", "500 persons per sq km", "1,000 persons per sq km"],
        "A census town needs a population of at least 5,000, at least 75 per cent of male main workers outside agriculture and a density of at least 400 persons per sq km.",
        doubt=(1, "Census criteria have been stable since 1961 in substance; confirm wording for the next Census."))
    k.f("In Census terminology, a 'statutory town' is a place that:",
        "Has a notified urban local body", ["Meets population tests alone", "Lies near a metropolitan city", "Has over one lakh people"],
        "Statutory towns are places with a municipality, corporation, cantonment board or notified town area committee. Census towns, by contrast, qualify by meeting demographic and economic criteria.")
    k.f("What is the minimum population required for a place to qualify as a census town?",
        "5,000", ["2,000", "10,000", "20,000"],
        "A census town must have at least 5,000 people along with the workforce and density tests. All three conditions must be met together.")
    k.f("Agricultural labourers who move to towns during the lean farm season and return home for the harvest are an example of:",
        "Seasonal migration", ["Permanent migration", "International migration", "Forced migration"],
        "Seasonal or circular migration involves temporary movement tied to the agricultural cycle. The migrant keeps a base in the home village.")
    k.f("Which of the following is a 'pull' factor for rural-to-urban migration?",
        "Better job opportunities in cities", ["Drought in the home village", "Lack of farmland in the village", "Caste conflict in the village"],
        "Pull factors attract people to the destination, such as jobs, wages and services in cities. Drought, landlessness and conflict push people out of their place of origin.")
    k.f("In Census of India size classification, a Class I town has a population of at least:",
        "1,00,000", ["50,000", "20,000", "10,00,000"],
        "Towns with one lakh or more people are Class I, while 50,000-99,999 is Class II. Cities of ten lakh or more are often referred to as million-plus cities.", lv="L2")
    k.o("According to the Harris-Todaro model, rural-urban migration is driven mainly by the difference between:",
        "Expected urban and rural incomes", ["Actual urban and rural wages", "Urban and rural price levels", "Urban and rural population sizes"],
        "Harris and Todaro argued that migrants weigh the urban wage by the probability of getting an urban job. Migration continues as long as expected urban income exceeds rural income.")
    key, wr = stm("1 and 2 only")
    k.o("Consider the following statements about the Harris-Todaro model:\n1. It explains why migration to cities can continue despite high urban unemployment.\n2. Creating more urban jobs can raise urban unemployment by inducing further migration.\n3. It assumes migrants respond only to actual wages and ignore the chance of finding a job.\nWhich of the statements given above is/are correct?",
        key, wr,
        "Because migrants respond to expected income, new urban jobs raise the probability of employment and attract more migrants than the jobs created, often called the Todaro paradox. Statement 3 contradicts the model's central idea.", lv="L4")
    key, wr = stm("1 and 2 only")
    k.o("Consider the following statements about census towns in India:\n1. They must have a population of at least 5,000.\n2. At least 75 per cent of their male main workers must be engaged outside agriculture.\n3. They are by definition governed by an urban local body.\nWhich of the statements given above is/are correct?",
        key, wr,
        "Census towns qualify on demographic and economic criteria and are often still administered by rural Panchayats. A place with an urban local body is a statutory town, so statement 3 is wrong.",
        doubt=(1, "Census-town criteria are long-standing but are defined by the Census office for each Census."))
    k.o("In the Census, a person whose previous usual residence differs from the place of enumeration is counted as a migrant on the basis of:",
        "Place of last residence", ["Place of birth", "Place of work", "Place of registration"],
        "The Census records migration by place of birth and by place of last residence. A person enumerated somewhere other than the previous usual residence is a migrant by last residence.",
        doubt=(1, "Two Census migration concepts are standard; wording of the definition paraphrased."))
    k.o("Urban population growth that outpaces the growth of industrial jobs and urban infrastructure is termed:",
        "Over-urbanisation", ["Counter-urbanisation", "Suburbanisation", "Re-urbanisation"],
        "Over-urbanisation describes cities growing faster than their economic base and services, leading to slums and informal work. Counter-urbanisation is movement away from large cities.", lv="L2")
    k.o("In the Lewis dual-sector model, development proceeds as surplus labour moves from the:",
        "Subsistence to capitalist sector", ["Capitalist to subsistence sector", "Urban to rural informal sector", "Industry to services sector"],
        "Arthur Lewis argued that surplus labour in traditional agriculture can be absorbed by the modern capitalist sector at a near-constant wage. Reinvested profits expand the modern sector until the surplus is exhausted.")
