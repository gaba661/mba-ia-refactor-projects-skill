module.exports = ({ reportService }) => ({
    financialReport: async (req, res) => {
        res.json(await reportService.financialReport());
    },
});
