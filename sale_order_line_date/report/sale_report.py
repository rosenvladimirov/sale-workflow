# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import tools
from odoo import api, fields, models


class SaleReport(models.Model):
    _inherit = "sale.report"

    co_name = fields.Char('Customer PO')
    co_date = fields.Date('Customer PO Date', readonly=True)

    def _select(self):
        select_str = super(SaleReport, self)._select()
        select_str += """,
                ds.name as co_name, ds.date_confirmed as co_date
        """
        return select_str

    def _from(self):
        form_str = super(SaleReport, self)._from()
        form_str += """ left join sale_order_line_sale_order_line_dates_rel dd on (dd.sale_order_line_id=l.id)
                        left join sale_order_line_dates ds on (dd.sale_order_line_dates_id=ds.id)
        """
        return form_str

    def _group_by(self):
        group_by_str = super(SaleReport, self)._group_by()
        group_by_str += """,
                ds.name, ds.date_confirmed
        """
        return group_by_str
