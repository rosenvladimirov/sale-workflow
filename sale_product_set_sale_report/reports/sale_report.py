# Copyright 2021 BioPrint - Rosen Vladimirov
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html)

from odoo import fields, models


class SaleReport(models.Model):
    _inherit = "sale.report"

    product_set_id = fields.Many2one(
        'product.set',
        string='Product set',
    )

    def _select(self):
        select_str = super(SaleReport, self)._select()
        select_str += """
            , l.product_set_id
            """
        return select_str

    def _group_by(self):
        group_by_str = super(SaleReport, self)._group_by()
        group_by_str += ", l.product_set_id"
        return group_by_str
