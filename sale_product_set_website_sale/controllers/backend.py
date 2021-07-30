# -*- coding: utf-8 -*-

import babel

from datetime import datetime, timedelta, time

from odoo import fields, http, _
from odoo.addons.website.controllers.backend import WebsiteBackend
from odoo.http import request


class WebsiteSaleBackend(WebsiteBackend):

    @http.route()
    def fetch_dashboard_data(self, date_from, date_to):
        results = super(WebsiteSaleBackend, self).fetch_dashboard_data(date_from, date_to)

        sales_values = dict(
            order_carts_empty_count=0,
        )

        date_date_from = fields.Date.from_string(date_from)
        date_date_to = fields.Date.from_string(date_to)
        datetime_from = datetime.combine(date_date_from, time.min)
        datetime_to = datetime.combine(date_date_to, time.max)

        sale_order_domain = [
            ('team_id', 'in', request.env['crm.team'].search([('team_type', '=', 'website')]).ids),
            ('date_order', '>=', fields.Datetime.to_string(datetime_from)),
            ('date_order', '<=', fields.Datetime.to_string(datetime_to))]

        sales_values.update(
            order_carts_empty_count=request.env['sale.order'].search_count(sale_order_domain + [
                ('is_empty_cart', '=', True),
                ('cart_recovery_email_sent', '=', False)
            ]),
        )
        results['dashboards']['sales']['summary'].update(sales_values)

        return results
